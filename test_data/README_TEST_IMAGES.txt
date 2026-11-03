
MEDVISION AI — WEB TEST IMAGE SET

Source:
VinBigData / VinDr-CXR validation split used by this project.

Total target:
- 70 positive test slots
  = 5 images for each of 14 findings
- 30 all-zero images

Important:
An image can contain more than one positive finding.

Use:
ground_truth.csv
or
ground_truth_14_labels.csv

to compare the web model output with the consensus labels.

ALL_ZERO means:
No positive finding among the current 14 consensus labels.

It does NOT mean that the patient is clinically proven completely healthy.

These images are for model/demo testing only.
