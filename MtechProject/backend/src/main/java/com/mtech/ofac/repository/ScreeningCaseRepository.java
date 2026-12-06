package com.mtech.ofac.repository;

import com.mtech.ofac.entity.ScreeningCaseEntity;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface ScreeningCaseRepository extends JpaRepository<ScreeningCaseEntity, String> {
    List<ScreeningCaseEntity> findAllByOrderByUpdatedAtDesc();
    List<ScreeningCaseEntity> findAllByWorkflowStatusOrderByUpdatedAtDesc(String workflowStatus);
}