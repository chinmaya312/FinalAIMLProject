package com.mtech.ofac.model;

import java.util.List;
import java.util.Map;

public record ScreeningCase(
        String transactionId,
        String status,
        double riskScore,
        double matchScore,
        String matchedName,
        String explanation,
        List<String> watchlistCandidates,
        String workflowStatus,
        String analystDecision,
        String analystComment,
        String createdAt,
        String updatedAt,
        String modelBackend,
        String modelVersion,
        Map<String, Double> featureContributions
) {
}
