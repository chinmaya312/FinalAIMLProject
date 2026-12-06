package com.mtech.ofac.service;

import com.mtech.ofac.model.PaymentScreeningRequest;
import com.mtech.ofac.model.ScreeningResponse;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.net.ProxySelector;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.List;
import java.util.Map;

@Service
public class ScreeningService {

    private final HttpClient httpClient;
    private final ObjectMapper objectMapper;
    private final String mlServiceUrl;

    public ScreeningService(ObjectMapper objectMapper,
                            @Value("${ml.service.url}") String mlServiceUrl) {
        this.httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .proxy(ProxySelector.of(null))
                .connectTimeout(Duration.ofSeconds(5))
                .build();
        this.objectMapper = objectMapper;
        this.mlServiceUrl = mlServiceUrl;
    }

    public ScreeningResponse screenPayment(PaymentScreeningRequest request) {
        try {
            String requestBody = objectMapper.writeValueAsString(request);
            HttpRequest httpRequest = HttpRequest.newBuilder()
                    .uri(URI.create(mlServiceUrl + "/screen"))
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(requestBody))
                    .build();

            HttpResponse<String> response = httpClient.send(httpRequest, HttpResponse.BodyHandlers.ofString());
            if (response.statusCode() >= 200 && response.statusCode() < 300) {
                return objectMapper.readValue(response.body(), ScreeningResponse.class);
            }
        } catch (IOException | InterruptedException exception) {
            if (exception instanceof InterruptedException) {
                Thread.currentThread().interrupt();
            }
        }

        // Fail-safe: when the ML service cannot be reached, never auto-clear a
        // payment. Route it to manual review and say clearly that no automated
        // assessment was made (no placeholder scores or candidate names).
        return new ScreeningResponse(
                request.transactionId(),
                "REVIEW",
                0.0,
                "ML service unavailable. No automated assessment was made; the payment is routed to manual review (fail-safe).",
                List.of(),
                null,
                0.0,
                "ML_UNAVAILABLE",
                null,
                null,
                "UNAVAILABLE",
                null,
                Map.of(),
                Map.of()
        );
    }
}
