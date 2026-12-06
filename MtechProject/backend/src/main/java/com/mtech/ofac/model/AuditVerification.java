package com.mtech.ofac.model;

/** Result of re-computing the audit hash chain. */
public record AuditVerification(
        boolean valid,
        long rowsChecked,
        long legacyRowsSkipped,
        Long firstBrokenRowId,
        String message
) {
}
