# Technical Requirements: Bank Money Transfer Service

## Technology Stack
Python 3.9 or later, standard library only, in-memory storage.

## Components
TransferService runs transfers. Account holds the balance and frozen status. TransferResult is the transfer record. TransferError holds an error code and message.

## Technical Requirements
- TR-01: All money values shall use Decimal. Float amounts shall be rejected.
- TR-02: All validation shall finish before any balance is changed.
- TR-03: A lock shall make concurrent transfers thread-safe.
- TR-04: Each transfer shall take an idempotency key. Repeating a key with the same details shall return the original result without moving money again.
- TR-05: Every business rule failure shall raise TransferError with a specific error code.
- TR-06: Logs shall show only the last 4 characters of an account ID.
- TR-07: Limits, thresholds and rates shall be named constants.
- TR-08: All public methods shall have type hints and docstrings.
- TR-09: The daily limit shall use the Indian Standard Time calendar date.
- TR-10: Each transfer reference shall be a version 4 UUID.
