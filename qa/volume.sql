-- mission
INSERT INTO mission(id,title,status,zone_id,harvester_id,crew_id,closed_at,closed_by,route_version,created_by,created_at,updated_at)
SELECT -i,'Archive '||i,'CLOSED',1,1,1,now()-interval '1 month','dispatcher',1,'dispatcher',now()-interval '2 months',now()-interval '1 month'
FROM generate_series(%s::integer,%s::integer) i;
-- telemetry_event
INSERT INTO telemetry_event(id,external_event_id,mission_id,crew_id,lat,lon,equipment_status,event_time,received_at,processed_at,freshness_status)
SELECT -i,'archive-'||i,-1-mod(i-1,5000),1,24.5,54.1,'NORMAL',ts,ts,ts,'ACCEPTED'
FROM generate_series(%s::integer,%s::integer) i CROSS JOIN (SELECT now()-interval '45 days' ts) d;
-- audit_event
INSERT INTO audit_event(id,actor_login,actor_role,action,object_type,object_id,mission_id,created_at)
SELECT -i,'dispatcher','ROLE_SUPPLY_MANAGER','MISSION_CREATED','mission',-1-mod(i-1,5000),-1-mod(i-1,5000),now()-interval '2 months'
FROM generate_series(%s::integer,%s::integer) i;
-- event_publication_archive
INSERT INTO event_publication_archive(id,listener_id,event_type,serialized_event,publication_date,completion_date,status)
SELECT gen_random_uuid(),'qa','ArchiveFixture',json_build_object('ord',i)::text,now()-interval '1 month',now()-interval '1 month','COMPLETED'
FROM generate_series(%s::integer,%s::integer) i;
