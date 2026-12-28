# Read the original coupon export's trailing space

The [first capture](../gfrp-coupon-transfer-v1/README.md) stopped
when the empty terminal field contained one ASCII space. This
revision keeps the publisher's exact original files and hashes
and strips that one space at the line boundary while reading.
The original parser and independent audit still check the four
numeric fields. The cohort, fit, weights and error criteria
retain their frozen settings. [Publisher archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
