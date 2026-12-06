package com.mtech.ofac.model;

import java.util.List;
import java.util.Map;

/**
 * Response of the ML service. The trailing fields are optional (null when the
 * ML service did not supply them, e.g. in fail-safe mode).
 */
public record ScreeningResponse(
        String transactionId,
        String status,
        double riskScore,
        String explanation,
        List<String> watchlistCandidates,
        String matchedName,
        double matchScore,
        String matchSource,
        Double baselineScore,
        Double embeddingScore,
        String modelBackend,
        String modelVersion,
        Map<String, Double> featureContributions,
        Map<String, Double> thresholds
) {
}
