# Analysis summary

**Source:** the CC0 Food Delivery Sample Database. It is generated test data, not observations from a real delivery company. Interpret all numbers as a worked sample analysis only.

- The 400 order rows join to 400 delivery records. Mean pickup-to-delivered time is **26.08 minutes**; all 400 durations are valid under the stated 0–180 minute rule.
- 100 of 400 orders have a restaurant review. Their average rating is **3.64/5**; 300 missing ratings remain null.
- The prepared top-ten table contains ten restaurants with at least one rating. Review counts are sparse (one to five for these top entries), so ranks are unstable. Five restaurants tie at 5.00 with one review each.
- There are no deliveries over 60 minutes in this source sample, so the long-delivery count is zero under that threshold.
- Ten orders have linked support tickets: four “Order arrived late,” two “Refund request,” two “Wrong order,” one “Courier issue,” and one “Coupon did not apply.” These are ticket subjects, not verified causes of the delivery duration.
- No duplicate order IDs, missing required IDs/restaurants, invalid durations, extreme durations, or out-of-range ratings were found in the joined data.

Reproduce with the commands in the README. Cite the dataset page and retain its generated-data limitation in presentations.
