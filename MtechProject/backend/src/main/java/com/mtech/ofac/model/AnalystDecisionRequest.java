package com.mtech.ofac.model;

import jakarta.validation.constraints.NotBlank;

public record AnalystDecisionRequest(
        @NotBlank String decision,
        String analystUser,
        String comment
) {
}