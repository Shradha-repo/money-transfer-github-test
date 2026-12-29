# Business Requirements: Bank Money Transfer Service

## Business Objective
Let bank customers transfer money between accounts safely, with clear limits and fees.

## Business Requirements
- BR-01: A customer shall be able to transfer money between two different existing accounts.
- BR-02: A single transfer shall be between 1.00 and 50,000.00, with at most 2 decimal places.
- BR-03: A transfer shall be rejected if the balance does not cover the amount plus the fee.
- BR-04: An account shall not send more than 50,000.00 per calendar day.
- BR-05: Transfers up to 10,000.00 shall be free. Larger transfers shall have a fee of 0.5% of the full amount.
- BR-06: A frozen account shall not send or receive money.
- BR-07: A customer shall receive a confirmation with a unique reference for each successful transfer.

## Acceptance Criteria
- AC-01: A transfer of 20,000.00 has a fee of 100.00.
- AC-02: A transfer from a frozen account is rejected.
