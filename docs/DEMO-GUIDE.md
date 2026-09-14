# Demo Guide

This guide walks through the end-to-end MedVision workflow.

## 1. Staff Workflow
1. Log in as **Staff** (`staff@example.com` / `CHANGE_ME_DEV_MINIMUM_12_CHARACTERS` or your dev seed password).
2. Navigate to **Patients** and select a demo patient (e.g., DEMO-P001) or create a new one.
3. Click **Create Study**.
4. Inside the study, add clinical data (symptoms, complaints).
5. Add laboratory results.
6. Upload an original **DICOM** file (uncompressed monochrome).
7. Submit and finish ingestion.

## 2. AI & Hermes Workflow
1. While logged in as Staff (or from the Study detail), click **Request AI Analysis**. 
2. The Celery worker will process the job using the Mock AI Adapter, returning a labeled development mock result.
3. Once AI completes, click **Request Hermes Assessment**. 
4. The Celery worker processes this, yielding an assessment (and any missing data requests). 
5. When complete, the study state moves to **READY FOR REVIEW**.

## 3. Doctor Workflow
1. Log out and log in as **Doctor** (`doctor@example.com`).
2. Open the **Worklist** and claim the study that is ready for review.
3. Click **DICOM Viewer** to view the original image. 
4. Verify image controls (zoom, pan, invert) and toggle the **AI Overlay** and **Doctor Annotations**.
5. Return to the study page and perform a **Doctor Review** (ACCEPT, EDIT, REJECT, or ADD findings). The Doctor Review is kept separate from the immutable AI result.
6. Draft the **Final Report**, sign it (ensuring immutability), and **Release** it to the patient.

## 4. Patient Portal
1. Log out and log in as the assigned **Patient** (e.g., `patient1@example.com`).
2. Navigate to the **Studies** or **Dashboard** view.
3. Observe that only the RELEASED report is visible. The internal AI inferences and Hermes details remain hidden from the patient.

## 5. Admin Workflow
1. Log out and log in as **Admin** (`admin@example.com`).
2. View the **Users** and **Roles** management screens.
3. View the **Audit** logs to see the immutable trail of actions performed (e.g., login, report sign, release).
