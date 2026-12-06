package com.mtech.ofac.repository;

import com.mtech.ofac.entity.ScreeningCaseAuditEntity;
import org.springframework.data.repository.Repository;

import java.util.List;
import java.util.Optional;

/**
 * Deliberately NOT a JpaRepository: the audit log is append-only, so this
 * interface exposes only insert and read operations (no update or delete).
 */
public interface ScreeningCaseAuditRepository extends Repository<ScreeningCaseAuditEntity, Long> {

    <S extends ScreeningCaseAuditEntity> S save(S entity);

    List<ScreeningCaseAuditEntity> findAllByTransactionIdOrderByCreatedAtDesc(String transactionId);

    List<ScreeningCaseAuditEntity> findAllByOrderByIdAsc();

    Optional<ScreeningCaseAuditEntity> findTopByOrderByIdDesc();
}
