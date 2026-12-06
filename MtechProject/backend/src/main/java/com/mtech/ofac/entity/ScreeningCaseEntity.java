package com.mtech.ofac.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Lob;
import jakarta.persistence.Table;

import java.time.Instant;

@Entity
@Table(name = "screening_cases")
public class ScreeningCaseEntity {

    @Id
    @Column(nullable = false, length = 128)
    private String transactionId;

    @Column(nullable = false, length = 32)
    private String status;

    @Column(nullable = false)
    private double riskScore;

    @Column(nullable = false)
    private double matchScore;

    @Column(length = 512)
    private String matchedName;

    @Lob
    @Column(nullable = false)
    private String explanation;

    @Lob
    @Column(nullable = false)
    private String watchlistCandidatesJson;

    @Column(nullable = false, length = 64)
    private String workflowStatus;

    @Column(length = 64)
    private String analystDecision;

    @Lob
    private String analystComment;

    @Column(nullable = false)
    private Instant createdAt;

    @Column(nullable = false)
    private Instant updatedAt;

    @Column(length = 128)
    private String modelBackend;

    @Column(length = 64)
    private String modelVersion;

    @Column(name = "baseline_score")
    private Double baselineScore;

    @Column(name = "embedding_score")
    private Double embeddingScore;

    @Column(length = 2000)
    private String featureContributionsJson;

    @Column(length = 512)
    private String thresholdsJson;

    public String getTransactionId() {
        return transactionId;
    }

    public void setTransactionId(String transactionId) {
        this.transactionId = transactionId;
    }

    public String getStatus() {
        return status;
    }

    public void setStatus(String status) {
        this.status = status;
    }

    public double getRiskScore() {
        return riskScore;
    }

    public void setRiskScore(double riskScore) {
        this.riskScore = riskScore;
    }

    public double getMatchScore() {
        return matchScore;
    }

    public void setMatchScore(double matchScore) {
        this.matchScore = matchScore;
    }

    public String getMatchedName() {
        return matchedName;
    }

    public void setMatchedName(String matchedName) {
        this.matchedName = matchedName;
    }

    public String getExplanation() {
        return explanation;
    }

    public void setExplanation(String explanation) {
        this.explanation = explanation;
    }

    public String getWatchlistCandidatesJson() {
        return watchlistCandidatesJson;
    }

    public void setWatchlistCandidatesJson(String watchlistCandidatesJson) {
        this.watchlistCandidatesJson = watchlistCandidatesJson;
    }

    public String getWorkflowStatus() {
        return workflowStatus;
    }

    public void setWorkflowStatus(String workflowStatus) {
        this.workflowStatus = workflowStatus;
    }

    public String getAnalystDecision() {
        return analystDecision;
    }

    public void setAnalystDecision(String analystDecision) {
        this.analystDecision = analystDecision;
    }

    public String getAnalystComment() {
        return analystComment;
    }

    public void setAnalystComment(String analystComment) {
        this.analystComment = analystComment;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(Instant createdAt) {
        this.createdAt = createdAt;
    }

    public Instant getUpdatedAt() {
        return updatedAt;
    }

    public void setUpdatedAt(Instant updatedAt) {
        this.updatedAt = updatedAt;
    }

    public String getModelBackend() {
        return modelBackend;
    }

    public void setModelBackend(String modelBackend) {
        this.modelBackend = modelBackend;
    }

    public String getModelVersion() {
        return modelVersion;
    }

    public void setModelVersion(String modelVersion) {
        this.modelVersion = modelVersion;
    }

    public Double getBaselineScore() {
        return baselineScore;
    }

    public void setBaselineScore(Double baselineScore) {
        this.baselineScore = baselineScore;
    }

    public Double getEmbeddingScore() {
        return embeddingScore;
    }

    public void setEmbeddingScore(Double embeddingScore) {
        this.embeddingScore = embeddingScore;
    }

    public String getFeatureContributionsJson() {
        return featureContributionsJson;
    }

    public void setFeatureContributionsJson(String featureContributionsJson) {
        this.featureContributionsJson = featureContributionsJson;
    }

    public String getThresholdsJson() {
        return thresholdsJson;
    }

    public void setThresholdsJson(String thresholdsJson) {
        this.thresholdsJson = thresholdsJson;
    }
}
