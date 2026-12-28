"""Complete source-row tables and exact outward score presentation."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import gzip
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/delamination-block-v1'
OUT = OWNER/'docs/results/2026/11-20'
sys.path.insert(0, str(STAGE))
import block_records as record
import block_audit as independent
from block_totals import ARMS, row_result

FREEZE = '5a068f73ddad0e6b8e0867c641fbb56f66df5e7a023e18021906c477c09cf121'


def decimal(value, lower, digits=6):
    scaled = Q(value)*10**digits
    integer = scaled.numerator//scaled.denominator if lower else -((-scaled).numerator//(-scaled).denominator)
    sign, magnitude = ('-' if integer < 0 else ''), abs(integer)
    return f'{sign}{magnitude//10**digits}.{magnitude%10**digits:0{digits}d}'


def interval(value):
    if value is None:
        return ['NA','NA']
    low, high = map(Q, value)
    assert low <= high and high-low <= Q(1,10**12)
    return [decimal(low, True), decimal(high, False)]


def score(group, arm, stratum='all'):
    return next(v for v in group['scores'] if v['population']=='common_causal_support' and v['stratum']==stratum and v['arm']==arm)


def gzip_bytes(raw):
    stream = io.BytesIO()
    with gzip.GzipFile(fileobj=stream, mode='wb', filename='', mtime=0) as output:
        output.write(raw)
    return stream.getvalue()


def csv_bytes(rows):
    output = io.StringIO(newline='')
    writer = csv.DictWriter(output, list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode()


def analyze():
    protocol = record.checked(FREEZE)
    report, audit = record.load(STAGE/'results/study.json'), record.load(STAGE/'results/audit.json')
    assert report['status'] == audit['status'] == 'PASS' and audit['freeze_sha256'] == report['freeze_sha256'] == FREEZE
    assert audit['study_sha256'] == record.sha(STAGE/'results/study.json') and audit['summary'] == report['counts']
    raw, tapes = record.uncompressed(STAGE/'results/tape.json.gz')
    assert record.encoded(tapes) == raw and record.digest(raw) == report['tape_sha256'] and len(raw) == report['tape_bytes']
    _, manifests = record.manifests()
    score_rows, comparisons, points, summaries = [], [], [], []
    block_outcomes = Counter()
    for given, tape, item in zip(report['records'], tapes, manifests, strict=True):
        assert given['record_id'] == tape['record_id'] == item['local']
        rid = item['local']
        for label, group in [('ALL',given['total'])]+[(b['block_id'],b) for b in given['blocks']]:
            for value in group['scores']:
                row = {'record_id':rid,'block':label,'population':value['population'],'stratum':value['stratum'],
                    'arm':value['arm'],'count':value['count']}
                for key, unit in [('mean_absolute_error_mm','MAE_mm'),('mean_signed_error_mm','bias_mm'),('mean_squared_error_mm2','MSE_mm2')]:
                    low, high = interval(value[key])
                    row[unit+'_low'],row[unit+'_high'] = low,high
                score_rows.append(row)
            for stratum in ['all','partial','mature']:
                causal, persistence = [score(group,a,stratum) for a in ['causal','persistence']]
                assert causal['count'] == persistence['count']
                n = causal['count']
                if n:
                    clo, chi = map(Q, causal['mean_absolute_error_mm'])
                    plo, phi = map(Q, persistence['mean_absolute_error_mm'])
                    outcome = 'CAUSAL_LOWER_MAE' if chi < plo else 'PERSISTENCE_LOWER_MAE' if phi < clo else 'NUMERIC_ENCLOSURES_OVERLAP'
                    reduction = [decimal(plo-chi,True),decimal(phi-clo,False)]
                else:
                    outcome,reduction = 'NO_SCORABLE_TARGETS',['NA','NA']
                comparisons.append({'record_id':rid,'block':label,'stratum':stratum,'common_count':n,
                    'causal_MAE_low_mm':interval(causal['mean_absolute_error_mm'])[0],
                    'causal_MAE_high_mm':interval(causal['mean_absolute_error_mm'])[1],
                    'persistence_MAE_low_mm':interval(persistence['mean_absolute_error_mm'])[0],
                    'persistence_MAE_high_mm':interval(persistence['mean_absolute_error_mm'])[1],
                    'persistence_minus_causal_MAE_low_mm':reduction[0],'persistence_minus_causal_MAE_high_mm':reduction[1],
                    'descriptive_outcome':outcome})
                if label != 'ALL' and stratum == 'all':
                    block_outcomes[outcome] += 1
        data, blocks = independent.parse((STAGE/'source'/rid).read_bytes())
        for first,end in blocks:
            for i in range(first,end):
                proof = tape['rows'][i][:5]+[Q(v) if v is not None else None for v in tape['rows'][i][5:]]
                value = row_result(data,i,proof,first,end,protocol)
                row = {'record_id':rid,'data_row_index':i,'N_cycles':data[i][0],'block':data[i][2],
                    'reported_Gmax_Gc_exact':str(data[i][1]),'coordinate_mm_exact':str(Q(data[i][3],10000)),
                    'published_rate_mm_cycle_exact':str(data[i][4]),'published_VA_CA_ratio_exact':str(data[i][5]),
                    'causal_left_row':proof[0],'causal_right_row':proof[1],'causal_points':value['causal_points'],
                    'causal_span_cycles':value['causal_span_cycles'],'causal_mature':value['mature'],
                    'centred_left_row':proof[2],'centred_right_row':proof[3],
                    'centred_future_points':value['centred_future_points'],'centred_lookahead_cycles':value['centred_lookahead_cycles'],
                    'target_status':value['target_status'],'target_row':proof[4],
                    'actual_horizon_cycles':value['actual_horizon_cycles'] if proof[4] >= 0 else 'NA'}
                for arm,rate,error in zip(ARMS,value['rates'],value['errors_mm'],strict=True):
                    row[arm+'_rate_mm_cycle_exact'] = str(rate) if rate is not None else 'NA'
                    row[arm+'_error_mm_exact'] = str(error) if error is not None else 'NA'
                points.append(row)
        summaries.append({'record_id':rid,'source_rows':len(data),'counts':given['total']['counts'],
            'common_causal_support':{a:score(given['total'],a) for a in ARMS},
            'source_level_comparisons':[r for r in comparisons if r['record_id']==rid and r['block']=='ALL']})
    assert (len(score_rows),len(comparisons),len(points)) == (1152,144,16777)
    point_raw = csv_bytes(points)
    assert len(point_raw) <= 8388608
    payloads = {'delamination-block-scores.csv':csv_bytes(score_rows), 'delamination-block-comparisons.csv':csv_bytes(comparisons),
        'delamination-block-points.csv.gz':gzip_bytes(point_raw)}
    analysis = {'status':'PASS','version':record.VERSION,'freeze_sha256':FREEZE,
        'study_sha256':record.sha(STAGE/'results/study.json'),'audit_sha256':record.sha(STAGE/'results/audit.json'),
        'counts':report['counts'],'record_summaries':summaries,'block_MAE_outcomes':dict(sorted(block_outcomes.items())),
        'CSV_rows':{'scores':len(score_rows),'comparisons':len(comparisons),'points':len(points)},
        'point_CSV_canonical_sha256':record.digest(point_raw),'point_CSV_canonical_bytes':len(point_raw),
        'display_semantics':'Outward six-decimal arithmetic presentation of reported-coordinate scores;not metrology,confidence,independent specimens or physical-life validation.',
        'equal_information_online_arms':['persistence','causal'],'retrospective_diagnostics_only':['centred_retrospective','source_retrospective'],
        'physical_material_law_identified':False,'prospective_validation':False,'native_predictor_admitted':False,'limits':protocol['limits']}
    return analysis,{'delamination-block-scores.csv':score_rows,'delamination-block-comparisons.csv':comparisons,'delamination-block-points.csv.gz':points},payloads


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    analysis,tables,payloads = analyze()
    payloads['delamination-block-analysis.json'] = record.encoded(analysis)
    for name,raw in payloads.items():
        path = OUT/name
        if args.check:
            assert path.read_bytes() == raw
        else:
            with path.open('xb') as stream:
                stream.write(raw)
    print({'status':'PASS','CSV_rows':analysis['CSV_rows'],'block_MAE_outcomes':analysis['block_MAE_outcomes']})


if __name__ == '__main__':
    main()
