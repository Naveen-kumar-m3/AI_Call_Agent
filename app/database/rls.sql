-- Enable Row-Level Security on tenant-owned tables
ALTER TABLE knowledge_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_ingestion_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE call_logs ENABLE ROW LEVEL SECURITY;

-- Policies: allow rows only when tenant_id matches current session setting
-- (Note: PostgreSQL superuser 'postgres' bypasses RLS by default;
--  in production, connect your API with a non-superuser app role.)
DROP POLICY IF EXISTS tenant_isolation_docs ON knowledge_documents;
CREATE POLICY tenant_isolation_docs ON knowledge_documents
    USING (tenant_id::text = current_setting('app.current_tenant_id', true));

DROP POLICY IF EXISTS tenant_isolation_chunks ON knowledge_chunks;
CREATE POLICY tenant_isolation_chunks ON knowledge_chunks
    USING (tenant_id::text = current_setting('app.current_tenant_id', true));

DROP POLICY IF EXISTS tenant_isolation_jobs ON knowledge_ingestion_jobs;
CREATE POLICY tenant_isolation_jobs ON knowledge_ingestion_jobs
    USING (tenant_id::text = current_setting('app.current_tenant_id', true));

DROP POLICY IF EXISTS tenant_isolation_calls ON call_logs;
CREATE POLICY tenant_isolation_calls ON call_logs
    USING (tenant_id::text = current_setting('app.current_tenant_id', true));