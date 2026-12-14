"""Reuse the pinned primary source parser; retain all six cells and old roles."""
import record


def cohort():
    return record.module('_continuous_old_source', record.PARENT/'sources.py').cohort()


def specifications():
    return [
        {'case_id': record.NAMES[0]+':continuous_ordered', 'records': [record.NAMES[0]], 'sharing': 'record', 'parent_case_id': record.NAMES[0]+':gamma_ordered'},
        {'case_id': record.NAMES[1]+':continuous_ordered', 'records': [record.NAMES[1]], 'sharing': 'record', 'parent_case_id': record.NAMES[1]+':gamma_ordered'},
        {'case_id': 'pooled:record_continuous_ordered', 'records': record.NAMES, 'sharing': 'record', 'parent_case_id': 'pooled:record_gamma_ordered'},
        {'case_id': 'pooled:shared_continuous_ordered', 'records': record.NAMES, 'sharing': 'shared', 'parent_case_id': 'pooled:gamma_ordered'}]
