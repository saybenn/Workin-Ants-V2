BEGIN READ ONLY;
SET LOCAL TIME ZONE 'UTC';
WITH fixture(label,profile_id,user_id,receipt_id,history_id,evidence_id,lifecycle_id,intent_id,decision_ref,
             semantic_key,request_id,correlation_id,fingerprint) AS (VALUES
  ('primary', 'cdfa190f-3235-5c98-b217-bf27a5d03d66'::uuid, '8136b2ae-cea6-5c8d-a04e-9bd70784c943'::uuid, 'ebc5b1de-0496-567d-820a-12499c92d32d'::uuid, 'd819bc18-7905-556e-bf07-4f21f62362a0'::uuid, '236df9dc-6084-5d71-8e7e-a97919fa2b21'::uuid, '5699ca7e-1df1-5d47-84d9-6bdabfb7c8f3'::uuid, '6be93914-5cc2-5cc0-a5b6-0906f8b4add1'::uuid, 'p0d-customer-proof-primary-decision', 'customer-controls-app-write-two-genuine-sh004', 'p0d-customer-proof-primary', 'p0d-customer-proof-primary-correlation', '7299619aea58ddc7969b1e92da224f65597c5fe70455bfdf3c7dbfffb3dce099'),
  ('rollback', 'a806260b-2295-579f-a3ec-3173582e0528'::uuid, '0c0ba942-ce1f-5fd4-aa1f-466be695de97'::uuid, '1704d3f1-aff9-5966-8f59-21133dc56fab'::uuid, '21a2dcae-1108-562d-ab32-949e3bfb89c6'::uuid, '349910bd-d824-5ef1-9002-f5af304e4cfb'::uuid, '1ec53d47-ba14-511f-bf2a-15f385897966'::uuid, 'e73fa313-1b3b-5da2-8e55-11d272d51d95'::uuid, 'p0d-customer-proof-rollback-decision', 'p0d-customer-proof-rollback-key', 'p0d-customer-proof-rollback', 'p0d-customer-proof-rollback-correlation', 'a3871ea88bb266979a0df532f42c69cc4ed42c5bf30a7d944490fb29919e99b2')
),
rows AS (
 SELECT f.label,'customer' AS kind,to_jsonb(c) AS body FROM fixture f JOIN app.customer_profiles c ON c.id=f.profile_id
 UNION ALL SELECT f.label,'command',to_jsonb(q) FROM fixture f
   JOIN platform.runtime_command_receipt q ON q.id=f.receipt_id
 UNION ALL SELECT f.label,'history',to_jsonb(h) FROM fixture f
   JOIN app.customer_profile_lifecycle_event h ON h.id=f.history_id
 UNION ALL SELECT f.label,'evidence',to_jsonb(e) FROM fixture f
   JOIN platform.owner_mutation_evidence e ON e.id=f.evidence_id
 UNION ALL SELECT f.label,'lifecycle',to_jsonb(o) FROM fixture f
   JOIN platform.runtime_outbox_message o ON o.id=f.lifecycle_id
 UNION ALL SELECT f.label,'intent',to_jsonb(o) FROM fixture f
   JOIN platform.runtime_outbox_message o ON o.id=f.intent_id
),
row_counts AS (
 SELECT label,count(*) AS total,min(body->>'mutation_transaction_id') AS app_xid,
   count(DISTINCT body->>'mutation_transaction_id') AS distinct_xids,
   encode(sha256(convert_to(jsonb_object_agg(kind,body)::text,'UTF8')),'hex') AS group_hash
 FROM rows GROUP BY label
),
coherent AS (
 SELECT f.label,q.result_digest::text AS result_digest,
   q.result_body #>> '{value,receipt,recordedAt}' AS recorded_at
 FROM fixture f
 JOIN app.customer_profiles c ON c.id=f.profile_id AND c.user_id=f.user_id
   AND c.status='active' AND c.revision=0 AND c.privacy_generation=0
   AND c.display_name IS NULL AND c.avatar_media_id IS NULL AND c.city IS NULL
   AND c.state IS NULL AND c.country IS NULL AND c.archived_at IS NULL
 JOIN platform.runtime_command_receipt q ON q.id=f.receipt_id AND q.owner_module_id='customer_buyer_profile'
   AND q.operation='SH-004.v1' AND q.subject_scope='CustomerProfile:'||f.profile_id::text
   AND q.semantic_key=f.semantic_key AND q.fingerprint=f.fingerprint
   AND q.state='committed' AND q.source_revision=0 AND q.result_schema_id='SH-004.v1#/$defs/response'
   AND q.result_schema_version='1' AND q.result_digest=encode(sha256(convert_to(q.result_body::text,'UTF8')),'hex')
   AND q.result_body=jsonb_build_object('contract','SH-004.v1','requestId',f.request_id,'status','ok','value',
     jsonb_build_object('customerProfileId',f.profile_id,'userId',f.user_id,'lifecycle','active','sourceToken','0','receipt',
       jsonb_build_object('owner','customer_buyer_profile','id',f.receipt_id,'semanticKey',f.semantic_key,
         'fingerprint',f.fingerprint,'sourceToken','0','recordedAt',q.result_body #>> '{value,receipt,recordedAt}')))
 JOIN app.customer_profile_lifecycle_event h ON h.id=f.history_id AND h.command_receipt_id=f.receipt_id
   AND h.customer_profile_id=f.profile_id AND h.source_revision=0 AND h.from_status IS NULL AND h.to_status='active'
   AND h.name='customer.lifecycle_changed.v1' AND h.actor_user_id=f.user_id
 JOIN platform.owner_mutation_evidence e ON e.id=f.evidence_id AND e.command_receipt_id=f.receipt_id
   AND e.owner_module_id=q.owner_module_id AND e.aggregate_kind='CustomerProfile' AND e.aggregate_id=f.profile_id::text
   AND e.previous_revision IS NULL AND e.committed_revision=0 AND e.action=q.operation AND e.decision_ref=f.decision_ref
   AND e.evidence_schema_id='urn:workinants:database-review:owner-evidence:v1#/$defs/CustomerProfile'
   AND e.evidence_schema_version='1' AND e.evidence_digest=encode(sha256(convert_to(e.evidence_body::text,'UTF8')),'hex')
   AND e.evidence_body=jsonb_build_object('schema','database-owner-evidence.v1','owner','customer_buyer_profile',
     'model','CustomerProfile','primaryKey',jsonb_build_object('id',f.profile_id),'prior',NULL,
     'committed',jsonb_build_object('id',f.profile_id,'userId',f.user_id,'status','active','revision','0','privacyGeneration','0'),
     'decisionRef',f.decision_ref)
 JOIN platform.runtime_outbox_message l ON l.id=f.lifecycle_id AND l.ordinal=0 AND l.kind='event'
   AND l.name='customer.lifecycle_changed.v1'
   AND l.payload_schema_id='urn:workin-ants:types:v1#/$defs/EventPayload_customer_lifecycle_changed_v1'
   AND l.payload=jsonb_build_object('eventName','customer.lifecycle_changed.v1','customerProfileId',f.profile_id,
     'userId',f.user_id,'lifecycleRevision','0','safeState','active')
 JOIN platform.runtime_outbox_message d ON d.id=f.intent_id AND d.ordinal=1 AND d.kind='command'
   AND d.name='assignDefaultFreeTrack.v1'
   AND d.payload_schema_id='urn:workinants:database-review:foundation-payloads:v1#/$defs/assignDefaultFreeTrackCustomerCommand'
   AND d.payload=jsonb_build_object('sourceOwner','customer_buyer_profile','userId',f.user_id,'track','customer',
     'customerProfileId',f.profile_id,'sourceCreationRevision','0','sourceCreationReceipt',f.receipt_id,
     'semanticKey','customer_buyer_profile/'||f.profile_id::text||'/default-free-enrollment/v1')
 WHERE l.occurred_at=d.occurred_at AND date_trunc('milliseconds',l.occurred_at) =
   (q.result_body #>> '{value,receipt,recordedAt}')::timestamptz
 AND NOT EXISTS (
  SELECT 1 FROM platform.runtime_outbox_message o WHERE o.id IN (f.lifecycle_id,f.intent_id) AND NOT (
    o.command_receipt_id=f.receipt_id AND o.producer_owner=q.owner_module_id
    AND o.aggregate_kind='CustomerProfile' AND o.aggregate_id=f.profile_id::text
    AND o.source_revision=0 AND o.source_generation=0 AND o.schema_version='1'
    AND o.correlation_id=f.correlation_id AND o.causation_id=f.receipt_id::text
    AND o.correction_of_id IS NULL AND o.occurred_at=o.effective_at
    AND o.payload_hash=encode(sha256(convert_to(o.payload::text,'UTF8')),'hex')
  )
 )
),
track_fixture(label,work_id,track_command_id,effect_id,inbox_id,subscription_id,selection_id,grant_id,track_history_id,enrollment_id,subscription_evidence_id,selection_evidence_id,grant_evidence_id,attempt_id,track_decision,track_history_name,attempt_code) AS (VALUES
  ('primary', '7ce05560-4c08-5c4b-a975-9d521f2d2864'::uuid, 'e79b78bf-fa17-5263-946f-b87c9f57688c'::uuid, '9c6eecb1-9227-57ae-ad26-af67b16fb2dc'::uuid, '0f7891d4-591d-5482-861b-43f8322959c1'::uuid, 'c1893860-e4fc-5586-93d7-ea5a4c41e840'::uuid, '748589ea-c892-5dbd-aac7-6118cd855832'::uuid, 'c0f420f8-536a-592c-823c-3bdedc161867'::uuid, '145ff367-40dd-513e-9154-06f359a27a4d'::uuid, '69e01c0f-448a-5dfa-94b3-37096908e4d3'::uuid, '28c407fb-268a-5920-8c86-ea9ce249a38f'::uuid, '51e33be8-175c-5d0e-8c2e-8a5d0e01ea56'::uuid, '55cec1f1-cd70-5fbe-8258-838e7f3f264a'::uuid, 'c211ac77-7fca-54ba-a2c4-54bcc1258e0c'::uuid, 'worker-recovery-core-fixture.v1', 'synthetic-default-free-enrolled.v1', 'synthetic-worker-control-enrolled'),
  ('rollback', 'bd16c4aa-52bd-50f6-950e-c55e501f2b21'::uuid, 'c7fe92b9-2ef9-5892-bf43-794f3cf9d802'::uuid, 'c29de844-e0cd-5e7c-b5bc-4f7c11b1de2e'::uuid, '14808e33-b12d-5a3d-ac1e-933890dcc929'::uuid, '1000d3f0-487e-540f-92ae-d8e7afdc67c9'::uuid, 'cef4d2f2-6cd9-57d1-be42-947e3abf7f7f'::uuid, '735ec337-a191-577f-a787-d774b8e0a32a'::uuid, '592f784b-2e72-5672-aad7-867305367b10'::uuid, 'be2aa578-598a-5aae-9ffb-6caea3f701ea'::uuid, 'e8b0b375-03a8-5672-83a5-2f31a4590d70'::uuid, 'ee8cecab-8273-582c-8a33-530f1491703e'::uuid, '12425a5e-37f8-5d82-8e03-6bff8cc3c6d4'::uuid, 'bb6b4b90-adb3-56a3-938a-8f8e73f37de6'::uuid, 'worker-recovery-core-fixture.v1', 'synthetic-default-free-enrolled.v1', 'synthetic-worker-control-enrolled')
),
clock_sample AS MATERIALIZED (
  SELECT clock_timestamp() AS instant
),
catalog AS (
  SELECT p.id AS plan_id,d.id AS definition_id
  FROM app.track_plans p
  JOIN app.track_plan_entitlements b ON b.plan_id=p.id
  JOIN app.track_entitlement_definitions d ON d.id=b.entitlement_id
  WHERE p.id='91141536-7eb6-563b-8265-ee85eb4658dd' AND p.key='worker-control-synthetic-free'
    AND p.name='Synthetic SQL test only' AND p.track='customer' AND p.status='active'
    AND p.billing_model='free' AND p.version='worker-control-synthetic.v1' AND p.revision=0
    AND p.content_hash='a49b9655d7a26d743969acf3013d48cfe86a97f7cc4696333706f5d26daa5944'
    AND p.monthly_price_cents IS NULL AND p.currency='usd' AND p.metadata IS NULL AND p.description IS NULL
    AND p.display_order=0
    AND d.id='51cd4eff-240b-57c3-8e71-bc02d7310a73' AND d.key='worker-control-synthetic-boolean'
    AND d.label='Synthetic SQL test only' AND d.description IS NULL
    AND d.is_active AND d.track='customer' AND d.value_type='boolean' AND d.revision=0
    AND b.id='31cd3254-dbb5-56d3-bf5f-0b17dcede2d5' AND b.value_type='boolean' AND b.boolean_value
    AND b.int_value IS NULL AND b.decimal_value IS NULL AND b.string_value IS NULL AND b.json_value IS NULL
    AND b.usage_period IS NULL AND b.revision=0
    AND p.mutation_transaction_id=d.mutation_transaction_id AND d.mutation_transaction_id=b.mutation_transaction_id
),
exact_users AS (
  SELECT count(*)=2 AND count(DISTINCT u.mutation_transaction_id)=1 AS valid
  FROM fixture f JOIN app.users u ON u.id=f.user_id
  JOIN app.user_security_profiles s ON s.user_id=u.id
  WHERE u.revision=0 AND u.privacy_generation=0 AND NOT u.is_public
    AND s.revision=0 AND s.security_generation=0
    AND u.mutation_transaction_id=s.mutation_transaction_id
    AND s.id=CASE f.label WHEN 'primary' THEN 'da6ccedd-93e4-5ac4-ac5a-0d27f686250f'::uuid
                          WHEN 'rollback' THEN '3a5b9ce7-046a-5883-b6bc-f1bbe4d27e27'::uuid END
),
exact_service AS (
  SELECT EXISTS (
    SELECT 1 FROM platform_private.identity_service_authorization a
    JOIN platform_private.identity_service_receipt r ON r.id=a.identity_receipt_id AND r.service_principal=a.service_principal
    WHERE a.service_principal='lease-revoke-worker.v1' AND a.identity_receipt_id='f23ed33a-575b-5ecd-95bd-2f573a7004a6'
      AND a.security_generation=0 AND r.security_generation=0 AND r.transition='bootstrap'
      AND r.identity_authorization_ref='synthetic-lease-revoke-worker-bootstrap.v1'
      AND r.previous_generation IS NULL AND r.previous_receipt_id IS NULL
      AND a.mutation_transaction_id=r.mutation_transaction_id AND a.revoked_at IS NULL AND r.revoked_at IS NULL
  ) AS valid
),
projected_work AS (
  SELECT f.label,jsonb_build_object(
    'id',w.id,
    'identity_exact',w.outbox_message_id=f.intent_id AND c.label IS NOT NULL AND w.next_attempt_at IS NULL
      AND w.handler_name='assignDefaultFreeTrack.v1'
      AND w.semantic_work_key='customer_buyer_profile/'||f.profile_id::text||'/default-free-enrollment/v1',
    'state',w.state,'fence',w.fence,'attempt',w.attempt_count,
    'deadline_ms',floor(extract(epoch FROM w.lease_expires_at)*1000)::bigint,
    'lease_digest_sha256',encode(sha256(convert_to(w.lease_token_hash::text,'UTF8')),'hex'),
    'effect_id',w.effect_receipt_id,'mutation_xid',w.mutation_transaction_id,
    'row_sha256',encode(sha256(convert_to(to_jsonb(w)::text,'UTF8')),'hex'),
    'identity_sha256',encode(sha256(convert_to((to_jsonb(w)-ARRAY['state','fence','attempt_count',
      'lease_token_hash','lease_expires_at','mutation_transaction_id','effect_receipt_id'])::text,'UTF8')),'hex'),
    'without_attachment_sha256',encode(sha256(convert_to((to_jsonb(w)-ARRAY[
      'mutation_transaction_id','effect_receipt_id'])::text,'UTF8')),'hex'),
    'live',coalesce(w.state='leased' AND w.lease_expires_at>clock_sample.instant,false)
  ) AS body
  FROM fixture f JOIN track_fixture tf USING(label)
  JOIN platform.runtime_work_item w ON w.id=tf.work_id
  LEFT JOIN coherent c USING(label) CROSS JOIN clock_sample
),
track_rows AS (
  SELECT tf.label,'command' AS kind,to_jsonb(c) AS body FROM track_fixture tf
    JOIN platform.runtime_command_receipt c ON c.id=tf.track_command_id
  UNION ALL SELECT tf.label,'effect',to_jsonb(e) FROM track_fixture tf
    JOIN platform.runtime_effect_receipt e ON e.id=tf.effect_id
  UNION ALL SELECT tf.label,'inbox',to_jsonb(i) FROM track_fixture tf
    JOIN platform.runtime_inbox_receipt i ON i.id=tf.inbox_id
  UNION ALL SELECT tf.label,'subscription',to_jsonb(s) FROM track_fixture tf
    JOIN app.track_subscriptions s ON s.id=tf.subscription_id
  UNION ALL SELECT tf.label,'selection',to_jsonb(b) FROM track_fixture tf
    JOIN app.track_base_selection b ON b.id=tf.selection_id
  UNION ALL SELECT tf.label,'history',to_jsonb(h) FROM track_fixture tf
    JOIN app.track_subscription_events h ON h.id=tf.track_history_id
  UNION ALL SELECT tf.label,'entitlement',to_jsonb(g) FROM track_fixture tf
    JOIN app.track_entitlement_grants g ON g.id=tf.grant_id
  UNION ALL SELECT tf.label,'enrollment',to_jsonb(r) FROM track_fixture tf
    JOIN app.track_enrollment_receipt r ON r.id=tf.enrollment_id
  UNION ALL SELECT tf.label,'subscription_evidence',to_jsonb(v) FROM track_fixture tf
    JOIN platform.owner_mutation_evidence v ON v.id=tf.subscription_evidence_id
  UNION ALL SELECT tf.label,'selection_evidence',to_jsonb(v) FROM track_fixture tf
    JOIN platform.owner_mutation_evidence v ON v.id=tf.selection_evidence_id
  UNION ALL SELECT tf.label,'entitlement_evidence',to_jsonb(v) FROM track_fixture tf
    JOIN platform.owner_mutation_evidence v ON v.id=tf.grant_evidence_id
  UNION ALL SELECT tf.label,'attempt',to_jsonb(a) FROM track_fixture tf
    JOIN platform.runtime_attempt a ON a.id=tf.attempt_id
),
track_counts AS (
  SELECT label,count(*) AS total,min(body->>'mutation_transaction_id') AS mutation_xid,
    count(DISTINCT body->>'mutation_transaction_id') AS distinct_xids,
    encode(sha256(convert_to(jsonb_object_agg(kind,body)::text,'UTF8')),'hex') AS group_hash
  FROM track_rows GROUP BY label
),
evidence_expectations AS (
  SELECT f.label,v.id,v.model,v.aggregate_id,jsonb_build_object(
    'schema','database-owner-evidence.v1','owner','track_subscription_entitlement',
    'model',v.model,'primaryKey',jsonb_build_object('id',v.aggregate_id),'prior',NULL,
    'committed',jsonb_build_object('id',v.aggregate_id,'userId',f.user_id,'track','customer','revision','0')||v.detail,
    'decisionRef',tf.track_decision
  ) AS expected_body
  FROM fixture f JOIN track_fixture tf USING(label)
  CROSS JOIN LATERAL (VALUES
    (tf.subscription_evidence_id,'TrackSubscription',tf.subscription_id,
     jsonb_build_object('status','active','provider','none')),
    (tf.selection_evidence_id,'TrackBaseSelection',tf.selection_id,
     jsonb_build_object('customerProfileId',f.profile_id,'candidateProfileId',NULL,'professionalProfileId',NULL,
       'subscriptionId',tf.subscription_id,'sourceGeneration','0')),
    (tf.grant_evidence_id,'TrackEntitlementGrant',tf.grant_id,
     jsonb_build_object('status','active','valueType','boolean'))
  ) AS v(id,model,aggregate_id,detail)
),
track_coherent AS (
  SELECT f.label,c.result_digest::text AS result_digest
  FROM fixture f JOIN track_fixture tf USING(label) JOIN coherent source USING(label)
  CROSS JOIN catalog ca
  JOIN platform.runtime_outbox_message d ON d.id=f.intent_id
  JOIN platform.runtime_work_item w ON w.id=tf.work_id AND w.outbox_message_id=d.id
    AND w.handler_name='assignDefaultFreeTrack.v1' AND w.semantic_work_key=d.payload->>'semanticKey'
    AND w.next_attempt_at IS NULL AND w.state='leased' AND w.fence=1 AND w.attempt_count=1
    AND w.lease_expires_at IS NOT NULL AND w.effect_receipt_id=tf.effect_id
  JOIN platform.runtime_command_receipt c ON c.id=tf.track_command_id
    AND c.owner_module_id='track_subscription_entitlement' AND c.operation=w.handler_name
    AND c.subject_scope='CustomerProfile:'||f.profile_id::text AND c.semantic_key=w.semantic_work_key
    AND c.fingerprint=d.payload_hash AND c.state='committed' AND c.source_revision=0
    AND c.result_schema_id='urn:workinants:database-review:foundation-payloads:v1#/$defs/assignDefaultFreeTrackCustomerResult'
    AND c.result_schema_version='1' AND c.result_digest=encode(sha256(convert_to(c.result_body::text,'UTF8')),'hex')
    AND c.result_body=jsonb_build_object('outcome','enrolled','selectionRevision','0','receipt',tf.enrollment_id)
  JOIN platform.runtime_effect_receipt e ON e.id=tf.effect_id AND e.command_receipt_id=c.id
    AND e.owner_module_id=c.owner_module_id AND e.operation=c.operation AND e.subject_scope=c.subject_scope
    AND e.semantic_effect_key=c.semantic_key AND e.fingerprint=c.fingerprint AND e.state='committed'
    AND e.source_revision=0 AND e.fence=w.fence AND e.result_schema_id=c.result_schema_id
    AND e.result_hash=c.result_digest AND e.committed_at<w.lease_expires_at
  JOIN platform.runtime_inbox_receipt i ON i.id=tf.inbox_id AND i.outbox_message_id=d.id
    AND i.consumer_owner=c.owner_module_id AND i.handler_name=c.operation AND i.payload_hash=d.payload_hash
    AND i.effect_receipt_id=e.id
  JOIN app.track_subscriptions s ON s.id=tf.subscription_id AND s.user_id=f.user_id
    AND s.plan_id=ca.plan_id AND s.track='customer' AND s.customer_profile_id=f.profile_id
    AND s.candidate_profile_id IS NULL AND s.professional_profile_id IS NULL AND s.revision=0
    AND s.status='active' AND s.provider='none'
    AND s.provider_customer_id IS NULL AND s.provider_subscription_id IS NULL AND s.provider_price_id IS NULL
    AND s.current_period_start IS NULL AND s.current_period_end IS NULL AND s.trial_ends_at IS NULL
    AND s.cancelled_at IS NULL AND s.ended_at IS NULL
  JOIN app.track_base_selection b ON b.id=tf.selection_id AND b.user_id=f.user_id
    AND b.track=s.track AND b.customer_profile_id=f.profile_id AND b.candidate_profile_id IS NULL
    AND b.professional_profile_id IS NULL AND b.subscription_id=s.id AND b.source_generation=0 AND b.revision=0
  JOIN app.track_subscription_events h ON h.id=tf.track_history_id AND h.subscription_id=s.id
    AND h.plan_id=s.plan_id AND h.user_id=f.user_id AND h.name=tf.track_history_name
    AND h.from_status IS NULL AND h.to_status=s.status AND h.provider=s.provider
    AND h.provider_event_id IS NULL AND h.metadata IS NULL
  JOIN app.track_entitlement_grants g ON g.id=tf.grant_id AND g.user_id=f.user_id AND g.subscription_id=s.id
    AND g.entitlement_id=ca.definition_id AND g.track=s.track AND g.customer_profile_id=f.profile_id
    AND g.candidate_profile_id IS NULL AND g.professional_profile_id IS NULL
    AND g.status='active' AND g.value_type='boolean' AND g.boolean_value AND g.int_value IS NULL
    AND g.decimal_value IS NULL AND g.string_value IS NULL AND g.json_value IS NULL AND g.revision=0
    AND g.source_plan_id=s.plan_id AND g.source_event_id=h.id
    AND g.expires_at IS NULL AND g.revoked_at IS NULL AND g.revoke_reason IS NULL
  JOIN app.track_enrollment_receipt r ON r.id=tf.enrollment_id AND r.user_id=f.user_id AND r.track=s.track
    AND r.profile_id=f.profile_id AND r.source_owner=d.producer_owner AND r.source_creation_revision=0
    AND r.selection_id=b.id AND r.selection_revision=0 AND r.semantic_key=c.semantic_key
    AND r.fingerprint=c.fingerprint AND r.result_code='enrolled' AND r.effect_receipt_id=e.id
  JOIN platform.runtime_attempt a ON a.id=tf.attempt_id AND a.work_item_id=w.id
    AND a.attempt_number=w.attempt_count AND a.fence=w.fence AND a.worker_id='lease-revoke-worker.v1'
    AND a.result='committed' AND a.reason_code=tf.attempt_code AND a.started_at<w.lease_expires_at
    AND a.started_at<=e.committed_at AND e.committed_at<=g.starts_at AND g.starts_at<=a.finished_at
  WHERE (SELECT count(*) FROM evidence_expectations k
    JOIN platform.owner_mutation_evidence v ON v.id=k.id AND v.command_receipt_id=c.id
      AND v.owner_module_id=c.owner_module_id AND v.aggregate_kind=k.model AND v.aggregate_id=k.aggregate_id::text
      AND v.previous_revision IS NULL AND v.committed_revision=0 AND v.action=c.operation
      AND v.decision_ref=tf.track_decision
      AND v.evidence_schema_id='urn:workinants:database-review:owner-evidence:v1#/$defs/'||k.model
      AND v.evidence_schema_version='1' AND v.evidence_body=k.expected_body
      AND v.evidence_digest=encode(sha256(convert_to(v.evidence_body::text,'UTF8')),'hex')
    WHERE k.label=f.label)=3
)
SELECT jsonb_build_object(
  'server_ms',(SELECT floor(extract(epoch FROM instant)*1000)::bigint FROM clock_sample),
  'restricted_clients',(SELECT count(*) FROM pg_stat_activity WHERE datname=current_database()
    AND usename IN ('wa_app_runtime','wa_worker','wa_context_issuer')),
  'seed',jsonb_build_object('users_exact',(SELECT valid FROM exact_users),
    'service_exact',(SELECT valid FROM exact_service),'catalog_exact',(SELECT count(*)=1 FROM catalog)),
  'cases',(SELECT jsonb_object_agg(f.label,jsonb_build_object(
    'customer',jsonb_build_object('count',coalesce(r.total,0),'distinct_xids',coalesce(r.distinct_xids,0),
      'xid',r.app_xid,'rows_sha256',r.group_hash,'coherent',c.label IS NOT NULL,
      'result_digest',c.result_digest,'recorded_at',c.recorded_at),
    'work',w.body,
    'track',jsonb_build_object('count',coalesce(t.total,0),'distinct_xids',coalesce(t.distinct_xids,0),
      'xid',t.mutation_xid,'rows_sha256',t.group_hash,'coherent',tc.label IS NOT NULL,'result_digest',tc.result_digest)))
    FROM fixture f LEFT JOIN row_counts r USING(label) LEFT JOIN coherent c USING(label)
    LEFT JOIN projected_work w USING(label) LEFT JOIN track_counts t USING(label)
    LEFT JOIN track_coherent tc USING(label))
);
COMMIT;
