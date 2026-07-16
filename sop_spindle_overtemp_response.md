# SOP-014: Spindle Overtemperature Response (VMC-850 Series)

**Document Owner:** Maintenance Engineering
**Applies to:** All VMC-850 vertical machining centers
**Revision:** 3.1

## 1. Purpose
Define the standard operator and technician response when a spindle overtemperature
alarm (SP-104) occurs, to prevent bearing damage and reduce unplanned downtime.

## 2. Trigger Condition
Spindle temperature sensor reads >= 85 C, OR two consecutive WARNING readings
(>=78 C) within a 20-minute window.

## 3. Operator Immediate Actions
1. Do NOT attempt to override or reset the alarm without inspection.
2. Allow spindle to coast to a stop; do not force a manual E-stop unless a crash
   condition is also present.
3. Check the coolant level sight glass and chiller display for fault codes.
4. Log the event in the shift log with timestamp, job number, and alarm code.
5. Notify the on-shift maintenance technician.

## 4. Technician Diagnostic Steps
1. Verify coolant flow rate at the spindle jacket inlet (nominal 10-14 L/min).
2. Inspect coolant filter element for clogging; replace if pressure drop exceeds
   spec (see Maintenance Manual Section 4, Table 4.2).
3. Check chiller unit ambient intake for obstruction.
4. If flow and filter are normal, check spindle bearing condition per Section 4.4
   (possible early bearing wear can also elevate heat generation).

## 5. Return to Service Criteria
- Spindle temperature stable below 70 C during a 15-minute idle warm-up run.
- No recurrence of WARNING-level readings during a test cut.
- Work order closed with root cause documented in the CMMS.

## 6. Escalation
If the same machine logs a second SP-104 event within 30 days, escalate to
senior maintenance engineer for full spindle cooling loop inspection.
