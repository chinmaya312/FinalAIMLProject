package com.mtech.ofac.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.mtech.ofac.entity.ScreeningCaseAuditEntity;
import com.mtech.ofac.entity.ScreeningCaseEntity;
import com.mtech.ofac.model.AuditVerification;
import com.mtech.ofac.model.ScreeningCase;
import com.mtech.ofac.model.ScreeningCaseAudit;
import com.mtech.ofac.model.ScreeningResponse;
import com.mtech.ofac.repository.ScreeningCaseAuditRepository;
import com.mtech.ofac.repository.ScreeningCaseRepository;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;

@Service
public class ScreeningCaseService {

    private final ScreeningCaseRepository caseRepository;
    private final ScreeningCaseAuditRepository auditRepository;
    private final ObjectMapper objectMapper;

    public ScreeningCaseService(ScreeningCaseRepository caseRepository,
                               ScreeningCaseAuditRepository auditRepository,
                               ObjectMapper objectMapper) {
        this.caseRepository = caseRepository;
        this.auditRepository = auditRepository;
        this.objectMapper = objectMapper;
    }

    public ScreeningCase recordScreening(ScreeningResponse response) {
        Instant now = Instant.now();
        Optional<ScreeningCaseEntity> existing = caseRepository.findById(response.transactionId());
        String workflowStatus = response.status().equals("CLEAR") ? "AUTO_CLEARED" : "PENDING_REVIEW";

        ScreeningCaseEntity entity = existing.orElseGet(ScreeningCaseEntity::new);
        entity.setTransactionId(response.transactionId());
        entity.setStatus(response.status());
        entity.setRiskScore(response.riskScore());
        entity.setMatchScore(response.matchScore());
        entity.setMatchedName(response.matchedName());
        entity.setExplanation(response.explanation());
        entity.setWatchlistCandidatesJson(Objects.requireNonNullElse(toJson(response.watchlistCandidates()), "[]"));
        entity.setModelBackend(response.modelBackend());
        entity.setModelVersion(response.modelVersion());
        entity.setBaselineScore(response.baselineScore());
        entity.setEmbeddingScore(response.embeddingScore());
        entity.setFeatureContributionsJson(toJson(response.featureContributions()));
        entity.setThresholdsJson(toJson(response.thresholds()));
        entity.setWorkflowStatus(workflowStatus);
        entity.setAnalystDecision(existing.map(ScreeningCaseEntity::getAnalystDecision).orElse(null));
        entity.setAnalystComment(existing.map(ScreeningCaseEntity::getAnalystComment).orElse(null));
        entity.setCreatedAt(existing.map(ScreeningCaseEntity::getCreatedAt).orElse(now));
        entity.setUpdatedAt(now);

        ScreeningCaseEntity saved = caseRepository.save(entity);
        addAudit(
            saved,
            existing.isPresent() ? "SCREENING_UPDATED" : "SCREENING_CREATED",
            "SYSTEM",
            "UNAVAILABLE".equals(response.modelBackend())
                ? "ML service unavailable - fail-safe manual review"
                : "Screening response persisted"
        );
        return toModel(saved);
    }

    public List<ScreeningCase> listCases(String workflowStatus) {
        List<ScreeningCaseEntity> entities;
        if (workflowStatus == null || workflowStatus.isBlank()) {
            entities = caseRepository.findAllByOrderByUpdatedAtDesc();
        } else {
            entities = caseRepository.findAllByWorkflowStatusOrderByUpdatedAtDesc(workflowStatus.trim().toUpperCase());
        }

        return entities.stream()
                .map(this::toModel)
                .toList();
    }

    public ScreeningCase applyDecision(String transactionId, String decision, String analystUser, String comment) {
        Optional<ScreeningCaseEntity> existing = caseRepository.findById(transactionId);
        if (existing.isEmpty()) {
            return null;
        }

        String normalizedDecision = decision.trim().toUpperCase();
        String normalizedUser = (analystUser == null || analystUser.isBlank()) ? "ANALYST_UI" : analystUser.trim();
        ScreeningCaseEntity entity = existing.get();
        entity.setWorkflowStatus("DECIDED");
        entity.setAnalystDecision(normalizedDecision);
        entity.setAnalystComment(comment);
        entity.setUpdatedAt(Instant.now());

        ScreeningCaseEntity saved = caseRepository.save(entity);
        addAudit(saved, "ANALYST_DECISION", normalizedUser, "Decision applied: " + normalizedDecision);
        return toModel(saved);
    }

    public List<ScreeningCaseAudit> getAuditTrail(String transactionId) {
        return auditRepository.findAllByTransactionIdOrderByCreatedAtDesc(transactionId).stream()
                .map(entity -> new ScreeningCaseAudit(
                        entity.getId(),
                        entity.getTransactionId(),
                        entity.getActionType(),
                        entity.getWorkflowStatus(),
                        entity.getAnalystDecision(),
                        entity.getAnalystUser(),
                        entity.getMatchedName(),
                        entity.getRiskScore(),
                        entity.getMatchScore(),
                        entity.getCreatedAt().toString(),
                        entity.getNote(),
                        entity.getModelBackend(),
                        entity.getModelVersion(),
                        entity.getExplanationSnapshot(),
                        entity.getPreviousHash(),
                        entity.getRowHash()
                ))
                .toList();
    }

    private ScreeningCase toModel(ScreeningCaseEntity entity) {
        return new ScreeningCase(
                entity.getTransactionId(),
                entity.getStatus(),
                entity.getRiskScore(),
                entity.getMatchScore(),
                entity.getMatchedName(),
                entity.getExplanation(),
                fromJson(entity.getWatchlistCandidatesJson()),
                entity.getWorkflowStatus(),
                entity.getAnalystDecision(),
                entity.getAnalystComment(),
                entity.getCreatedAt().toString(),
                entity.getUpdatedAt().toString(),
                entity.getModelBackend(),
                entity.getModelVersion(),
                fromJsonMap(entity.getFeatureContributionsJson())
        );
    }

    /**
     * Appends one audit row. Synchronized so the hash chain is built in a
     * single order (one backend instance).
     */
    private synchronized void addAudit(ScreeningCaseEntity caseEntity, String actionType, String analystUser, String note) {
        ScreeningCaseAuditEntity audit = new ScreeningCaseAuditEntity();
        audit.setTransactionId(caseEntity.getTransactionId());
        audit.setActionType(actionType);
        audit.setWorkflowStatus(caseEntity.getWorkflowStatus());
        audit.setAnalystDecision(caseEntity.getAnalystDecision());
        audit.setAnalystUser(analystUser);
        audit.setMatchedName(caseEntity.getMatchedName());
        audit.setRiskScore(caseEntity.getRiskScore());
        audit.setMatchScore(caseEntity.getMatchScore());
        // Millisecond precision so the value survives the database round trip
        // exactly and the stored hash can be re-computed later.
        audit.setCreatedAt(Instant.now().truncatedTo(ChronoUnit.MILLIS));
        audit.setNote(note);
        // Provenance: what exactly produced this decision.
        audit.setModelBackend(caseEntity.getModelBackend());
        audit.setModelVersion(caseEntity.getModelVersion());
        audit.setExplanationSnapshot(truncate(caseEntity.getExplanation(), 4000));
        audit.setFeatureContributionsJson(caseEntity.getFeatureContributionsJson());
        audit.setThresholdsJson(caseEntity.getThresholdsJson());

        String previousHash = auditRepository.findTopByOrderByIdDesc()
                .map(ScreeningCaseAuditEntity::getRowHash)
                .orElse("");
        previousHash = previousHash == null ? "" : previousHash;
        audit.setPreviousHash(previousHash);
        audit.setRowHash(AuditChain.hash(previousHash, audit));
        auditRepository.save(audit);
    }

    /** Re-computes the whole hash chain and reports the first broken link, if any. */
    public AuditVerification verifyAuditChain() {
        String previous = "";
        long checked = 0;
        long legacy = 0;
        for (ScreeningCaseAuditEntity row : auditRepository.findAllByOrderByIdAsc()) {
            if (row.getRowHash() == null) {
                legacy++; // written before the chain existed (schema V3)
                previous = "";
                continue;
            }
            String storedPrevious = row.getPreviousHash() == null ? "" : row.getPreviousHash();
            if (!previous.equals(storedPrevious) || !AuditChain.hash(storedPrevious, row).equals(row.getRowHash())) {
                return new AuditVerification(false, checked, legacy, row.getId(),
                        "Audit chain broken at row " + row.getId() + ": content or order was altered.");
            }
            previous = row.getRowHash();
            checked++;
        }
        return new AuditVerification(true, checked, legacy, null, "Audit chain intact.");
    }

    private static String truncate(String value, int max) {
        return value == null || value.length() <= max ? value : value.substring(0, max);
    }

    private String toJson(Object values) {
        if (values == null) {
            return null;
        }
        try {
            return objectMapper.writeValueAsString(values);
        } catch (JsonProcessingException exception) {
            return null;
        }
    }

    private Map<String, Double> fromJsonMap(String value) {
        if (value == null || value.isBlank()) {
            return Map.of();
        }
        try {
            return objectMapper.readValue(value, new TypeReference<>() {});
        } catch (JsonProcessingException exception) {
            return Map.of();
        }
    }

    private List<String> fromJson(String value) {
        if (value == null || value.isBlank()) {
            return List.of();
        }
        try {
            return objectMapper.readValue(value, new TypeReference<>() {});
        } catch (JsonProcessingException exception) {
            return List.of();
        }
    }
}