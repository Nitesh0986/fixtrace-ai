# FIXTRACE Database Schema

FIXTRACE defines 10 relational tables managed via SQLAlchemy ORM (`backend/app/models/`) and Alembic migrations (`backend/alembic/versions/0001_initial_schema.py`).

## Tables

1. **`authorities`**: Road safety agencies (`id`, `name`, `code`, `jurisdiction`, `region`, `contact_email`, `created_at`).
2. **`users`**: Platform accounts with bcrypt hashes and RBAC roles (`admin`, `authority`, `inspector`, `maintenance`, `evaluator`), linked to `authorities`.
3. **`road_locations`**: Geospatial road segments (`latitude`, `longitude`, `geom_wkt` `POINT(lon lat)` for PostGIS compatibility, `road_category`, `road_type`, `highway_code`, `district`, `state`, `is_demo`).
4. **`interventions`**: Core intervention lifecycle records (`code` e.g. `INT-001`, `location_id`, `identified_hazard`, `severity`, `intervention_type`, `expected_outcome`, `status`, `verification_status`, `target_completion_date`, `next_inspection_due`, `before_image_url`, `after_image_url`, `is_demo`).
5. **`inspections`**: Longitudinal field inspections (`intervention_id`, `inspector_id`, `inspection_date`, GPS coordinates, `condition`, `notes`, `requires_maintenance`, `evidence_file_id`).
6. **`evidence_files`**: Uploaded photographic evidence metadata (`intervention_id`, `file_type`, `storage_path`, `public_url`, `sha256_hash`, `width`, `height`, `privacy_note`, `uploaded_by_id`).
7. **`ai_verifications`**: Auditable AI inference records (`intervention_id`, `before_evidence_id`, `after_evidence_id`, `model_name`, `model_version`, `gemini_used`, `detected_objects` JSON, `verification_status`, `confidence_score`, `uncertainty_flags` JSON, `comparison_summary` JSON, `requires_human_review`, `human_reviewed_by_id`, `human_override_status`, `human_review_notes`).
8. **`maintenance_alerts`**: Escalated infrastructure defects (`intervention_id`, `inspection_id`, `alert_type`, `severity`, `status`, `title`, `description`, `recommendation`, `assigned_to_id`, `resolved_at`).
9. **`effectiveness_measurements`**: Before/after speed and safety observations (`intervention_id`, `period`, `data_source_type`, `avg_speed_kmh`, `p85_speed_kmh`, `speed_limit_kmh`, `violation_rate_pct`, `accident_count`, `near_miss_count`).
10. **`activity_logs`**: Immutable audit trail (`user_id`, `action`, `entity_type`, `entity_id`, `details` JSON, `ip_address`, `created_at`).

## PostgreSQL + PostGIS Notes

In production with PostgreSQL + PostGIS, `road_locations.geom_wkt` stores standard Well-Known Text (`POINT(longitude latitude)`), enabling spatial indexing (`ST_GeomFromText(geom_wkt, 4326)`). In local development, SQLite runs cleanly with zero external database installation required.
