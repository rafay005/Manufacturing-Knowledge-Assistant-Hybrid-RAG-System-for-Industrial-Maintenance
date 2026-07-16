# SOP-021: Spindle Bearing Preload Fault (SP-118) Handling

**Document Owner:** Maintenance Engineering
**Applies to:** All VMC-850 vertical machining centers
**Revision:** 2.0

## 1. Purpose
Standardize the response to spindle bearing preload fault alarms to prevent
progressive bearing damage and repeated failures.

## 2. Trigger Condition
Bearing preload sensor reads below 60 N (spec range 60-70 N), or alarm code
SP-118 is raised by the control system.

## 3. Safety Requirement - Lockout/Tagout
Before any physical inspection of the spindle assembly:
1. Place the machine in E-stop and switch the main disconnect to OFF.
2. Apply a personal lockout lock and tag per site LOTO procedure LOTO-001.
3. Verify zero energy state by attempting a normal start (should fail).
4. Only qualified maintenance technicians may remove spindle covers.

## 4. Diagnostic Steps
1. Record the preload sensor trend for the last 24 hours from the historian.
2. Inspect for coolant ingress into the bearing cavity (a recurring root cause
   for this machine class - see repair history WO-4588).
3. Check drawbar air pressure (spec 0.5-0.6 MPa).
4. If preload cannot be restored by adjustment, replace the bearing pair
   (P/N SPB-4471) per Maintenance Manual Section 4.4 torque specifications
   (145-160 N.m, dry threads).

## 5. Recurrence Protocol
If this alarm recurs on the same machine within 6 months of a prior bearing
replacement, the technician must:
- Inspect coolant deflector alignment (known contributing factor).
- Document findings in the CMMS against the original work order.
- Consider shortening the preventive inspection interval for this specific unit.

## 6. Return to Service
- Preload verified in spec range (60-70 N) under no-load spin test.
- 4-hour burn-in run completed with vibration RMS below 3.5 mm/s.
- Work order closed with parts and torque values recorded.
