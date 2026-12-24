-- The switch and the manifest of the vault export relay. The file ID names a private
-- file, so the owner enters it here. It is in no flow, workflow backup or repository;
-- only a dump of this database holds it.
-- Safe to run again. Remove the row or set enabled = false to stop the relay.
CREATE SCHEMA IF NOT EXISTS vault_relay;

CREATE TABLE IF NOT EXISTS vault_relay.setting (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    manifest_file_id text NOT NULL CHECK (manifest_file_id ~ '^[A-Za-z0-9_-]{20,128}$'),
    enabled boolean NOT NULL DEFAULT false
);
