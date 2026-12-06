package com.mtech.ofac.model;

public record ScreeningCaseAudit(
        Long id,
        String transactionId,
        String actionType,
        String workflowStatus,
        String analystDecision,
        String analystUser,
        String matchedName,
        double riskScore,
        double matchScore,
        String createdAt,
        String note,
        String modelBackend,
        String modelVersion,
        String explanationSnapshot,
        String previousHash,
        String rowHash
) {
}
