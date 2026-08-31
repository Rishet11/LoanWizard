# LoanWizard Demo Script

## Setup

1. Open the Hugging Face web Space in a clean browser tab.
2. Confirm `NEXT_PUBLIC_USE_MOCK_PERCEPTION=true` on the public link.
3. Start the local ML service and keep its `/docs` page ready.

## Script

**[0:00] Open the landing page.**

"This is LoanWizard, a prototype video loan application. The public link replays a scripted
interview and returns an illustrative offer."

**[0:15] Point to the prototype data notice.**

"The prototype shows what local mode may collect and asks for consent before the interview."

**[0:25] Click "Start my session".**

"The public link uses a deterministic scripted session so reviewers are not blocked by camera
permissions."

**[0:40] Show the session page.**

Point to the recording indicator, prototype badge, video panel, form, and perception indicators.

"The scripted events use the same event bus as the local camera path to fill the application."

**[0:55] Watch the form fields appear.**

"The public demo replays name, employment, income, and loan amount. The local mode can populate
these fields from speech and camera signals."

**[1:15] Click "End call".**

"The public web flow returns a deterministic mock offer. The local service contains the Keras
scoring path."

**[1:30] Review the offer page.**

"The demo returns an illustrative amount, rate, and EMI."

Click "Why this offer?" to expand the reason codes.

"The prototype shows reason codes beside the offer."

**[1:45] Click "View prototype offer summary".**

"This is labelled as a demo artifact, not a lender-issued statement."

**[1:52] Click "Continue demo".**

"Enter any six digits. No OTP is sent. The final screen shows a session reference and lets you
download the prototype summary."

## Local path

Open `http://localhost:8000/docs` or run the `/offer` request from `docs/DEPLOYMENT.md`. Set
`NEXT_PUBLIC_USE_MOCK_PERCEPTION=false` and `NEXT_PUBLIC_ML_MODE=real` to test the local camera
and Keras paths.
