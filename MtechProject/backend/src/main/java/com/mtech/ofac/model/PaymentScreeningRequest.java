package com.mtech.ofac.model;

import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

public record PaymentScreeningRequest(
        @NotBlank String transactionId,
        @NotBlank String senderName,
        @NotBlank String receiverName,
        @NotBlank String senderCountry,
        @NotBlank String receiverCountry,
        @NotNull @DecimalMin("0.0") Double amount,
        @NotBlank String currency
) {
}
