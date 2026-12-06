package com.mtech.ofac.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import org.hibernate.annotations.Immutable;

import java.time.Instant;

/** Append-only: Hibernate never issues UPDATE statements for this entity. */
@Entity
@Immutable
@Table(name = "screening_case_audits")
public class ScreeningCaseAuditEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 128)
    private String transactionId;

    @Column(nullable = false, length = 48)
    private String actionType;

    @Column(nullable = false, length = 64)
    private String workflowStatus;

    @Column(length = 64)
    private String analystDecision;

    @Column(length = 128)
    private String analystUser;

    @Column(length = 512)
    private String matchedName;

    @Column(nullable = false)
    private double riskScore;

    @Column(nullable = false)
    private double matchScore;

    @Column(nullable = false)
    private Instant createdAt;

    @Column(nullable = false, length = 2048)
    private String note;

    @Column(length = 128)
    private String modelBackend;

    @Column(length = 64)
    private String modelVersion;

    @Column(length = 4000)
    private String explanationSnapshot;

    @Column(length = 2000)
    private String featureContributionsJson;

    @Column(length = 512)
    private String thresholdsJson;

    @Column(length = 64)
    private String previousHash;

    @Column(length = 64)
    private String rowHash;

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public String getTransactionId() {
        return transactionId;
    }

    public void setTransactionId(String transactionId) {
        this.transactionId = transactionId;
    }

    public String getActionType() {
        return actionType;
    }

    public void setActionType(String actionType) {
        this.actionType = actionType;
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

    public String getAnalystUser() {
        return analystUser;
    }

    public void setAnalystUser(String analystUser) {
        this.analystUser = analystUser;
    }

    public String getMatchedName() {
        return matchedName;
    }

    public void setMatchedName(String matchedName) {
        this.matchedName = matchedName;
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

    public Instant getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(Instant createdAt) {
        this.createdAt = createdAt;
    }

    public String getNote() {
        return note;
    }

    public void setNote(String note) {
        this.note = note;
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

    public String getExplanationSnapshot() {
        return explanationSnapshot;
    }

    public void setExplanationSnapshot(String explanationSnapshot) {
        this.explanationSnapshot = explanationSnapshot;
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

    public String getPreviousHash() {
        return previousHash;
    }

    public void setPreviousHash(String previousHash) {
        this.previousHash = previousHash;
    }

    public String getRowHash() {
        return rowHash;
    }

    public void setRowHash(String rowHash) {
        this.rowHash = rowHash;
    }
}
