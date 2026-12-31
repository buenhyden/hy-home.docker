---
title: "OpenBao Policy"
version: "1.6.6"
type: "operation/policy"
status: "active"
owner: "@buenhyden"
document_scope:
  subject: hy-home.docker
  layer: workspace
updated: "2026-12-31"
layer: "operations"
artifact_id: "POL-0085"
parent_ids:
- "REQ-0003"
created: "2026-09-19"
next_review_at: "2027-05-13"
---

# OpenBao Policy

## Purpose and Scope

### Objective

HOME secret control plane이다. 레거시 Vault는 2026-09-25 폐기되었으므로 현재 마이그레이션·복구 소스로 취급하지 않는다.

#### Authority

- Current owner: 이 정책이 OpenBao 운영 규칙을 소유한다.
- OpenBao 공식 TCP listener 파라미터: <https://openbao.org/docs/configuration/listener/tcp/>
- OpenBao 공식 authenticated root generation API: <https://openbao.org/docs/api/system/generate-root-token/>
- OpenBao 공식 deprecated legacy root generation API: <https://openbao.org/docs/api/system/generate-root/>
- unauthenticated generate-root를 다루는 OpenBao 공식 deprecation note: <https://openbao.org/community/deprecation/unauthed-generate-root/>
- authenticated root generation을 다루는 OpenBao 공식 release notes: <https://openbao.org/community/release-notes/2-6-0/>

### Applies To

`infra/03-security/openbao`와 `core / dev / local / security / secrets` 프로필 아래의 서비스
`openbao openbao-agent`.

#### Exclusions

폐기된 레거시 Vault는 이 정책의 대상이 아니다.

## Rules

### Requirements

| Rule ID | Condition | Requirement | Enforcement | Evidence |
| --- | --- | --- | --- | --- |
| POL-0085-R1 | 항상 | 필수: unseal/recovery 자료를 오프라인으로 유지한다 | none | none |
| POL-0085-R2 | 항상 | 금지: token/role_id/secret_id/렌더링된 파일을 로깅한다 | none | none |
| POL-0085-R3 | 서버 health | 필수: 현재 서버 health는 unsealed 상태만 허용한다 | none | none |
| POL-0085-R4 | Agent health | 금지: Agent health만으로 새 인증/출력 갱신과 secret 전달을 증명한 것으로 취급한다 | none | none |
| POL-0085-R5 | 기존 애플리케이션 Docker Secret | 금지: Agent 출력으로 자동 대체한다 | none | none |
| POL-0085-R6 | 사람이 하는 일반 관리 작업 | 필수: Keycloak backend OpenBao native OIDC로 발급된 non-root OpenBao 토큰을 사용한다 | none | none |
| POL-0085-R7 | 승인된 HOME 바인딩 | 필수: Keycloak 그룹 `/openbao-admins`/role `home-admin`/OIDC client `home-openbao`/operator policy `hy-home-operator`를 쓴다 | none | none |
| POL-0085-R8 | 사람 토큰 | 필수: policy TTL은 유한하다 | none | none |
| POL-0085-R9 | OpenBao UI 앞의 Gateway SSO | 금지: OpenBao native OIDC 인가의 대체로 취급한다 | none | none |
| POL-0085-R10 | Prometheus 인증 | 필수: 전용 service token으로 `sys/metrics`에 인증한다 | none | none |
| POL-0085-R11 | Prometheus service policy | 필수: 유일한 policy는 추적되는 `infra/03-security/openbao/config/policies/prometheus.hcl`이다 | none | none |
| POL-0085-R12 | Prometheus service policy | 필수: `sys/metrics`에 대한 `read`만 부여한다 | none | none |
| POL-0085-R13 | Prometheus 토큰 | 필수: 수동으로 발급해 `secrets/security/openbao/openbao_token.txt`에 저장한다 | none | none |
| POL-0085-R14 | Prometheus 토큰 | 필수: Prometheus만 마운트한다 | none | none |
| POL-0085-R15 | Prometheus 토큰 | 필수: 유한한 만료 전에 회전한다 | none | none |
| POL-0085-R16 | metrics 인증 | 금지: 인증 없는 metrics를 활성화한다 | none | none |
| POL-0085-R17 | metrics 인증 | 금지: root/human operator/renderer AppRole/renderer sink 토큰을 재사용한다 | none | none |
| POL-0085-R18 | policy 적용/토큰 발급·폐기/파일 작성/Prometheus 재생성 | 필수: 별도로 승인된 유지보수 기록을 갖춘다 | 수동 | 별도로 승인된 유지보수 기록 |
| POL-0085-R19 | 추적되는 policy/Compose/scrape 설정 | 금지: 실제 credential/runtime 변경의 증거로 취급한다(소스 계약만 증명한다) | none | none |
| POL-0085-R20 | hy-home.k8s 클러스터 | 필수: `kubernetes` auth method로 인증한다 | none | none |
| POL-0085-R21 | External Secrets service account(`external-secrets`/namespace `external-secrets`/audience `vault`) | 필수: 이 주체만 role `eso-read-platform`을 통해 로그인한다 | none | none |
| POL-0085-R22 | `eso-read-platform` policy | 필수: `secret/platform/{argocd,postgres-app,notifications,prometheus-api,grafana-api,k8s-otlp}`의 정확한 KV v2 data/metadata 경로만 읽는다 | none | none |
| POL-0085-R23 | `eso-read-platform` policy | 금지: wildcard/list/create/update/delete/sudo를 부여한다 | none | none |
| POL-0085-R24 | 클러스터 부트스트랩 토큰 | 필수: `k8s-bootstrap` 토큰 role에서만 발급한다(orphan/2시간 TTL/policy `k8s-bootstrap`의 `platform/argocd` 읽기) | none | none |
| POL-0085-R25 | 클러스터 재구축 | 허용: OIDC operator가 `auth/kubernetes/config`를 갱신하고 부트스트랩 토큰을 발급한다 | none | none |
| POL-0085-R26 | method 활성화/policy·role 작성/KV 항목 작성 | 필수: 승인된 root 세션을 요구한다 | 수동 | none |
| POL-0085-R27 | OpenBao Traefik route | 필수: 클러스터가 도달할 수 있도록 SSO나 IP allowlist 없이 유지한다 | none | none |
| POL-0085-R28 | 여섯 경로의 읽기 권한 | 필수: 사람이 쓰는 operator의 create/update 권한과 구분한다 | none | none |
| POL-0085-R29 | ESO 주체 | 필수: exact service-account/namespace/audience 바인딩을 유지한다 | none | none |
| POL-0085-R30 | 실제 설치된 정책/role과 경로 밖 거부 | 필수: 별도로 검증한다 | none | none |
| POL-0085-R31 | source나 문자열 하드닝 통과 | 금지: 실제 설치된 정책/role/경로 밖 거부의 증명으로 취급한다 | none | none |
| POL-0085-R32 | 이 교정 | 금지: 임의 권한 확대를 허용한다 | none | none |
| POL-0085-R33 | Root 토큰 | 필수: bootstrap/break-glass/유지보수 window의 임시 root(W1c/W2/W7과 이전 root 정리) 용도로만 사용한다 | none | none |
| POL-0085-R34 | 마지막으로 사용 가능한 root 토큰 | 금지: 동일한 유지보수 기록 안에서 human OIDC 로그인 성공/기대한 non-root policy를 가진 OpenBao 토큰/AppRole renderer 접근이 renderer ACL의 7개 소비자 KV data와 metadata 경로만 읽음/root recovery 방법 문서화가 모두 검증되기 전에 폐기한다 | none | none |
| POL-0085-R35 | 위 네 가지 검증 후 | 필수: root를 폐기하고 거부 결과를 같은 유지보수 기록에 남긴다 | none | 같은 유지보수 기록의 거부 결과 |
| POL-0085-R36 | `operator generate-root` | 필수: 인증된 `/sys/generate-root-token` 엔드포인트를 사용한다 | none | none |
| POL-0085-R37 | 권한 있는 사람이나 root 토큰이 남아 있지 않을 때 | 금지: Agent read-only 토큰을 root-generation 엔드포인트 호출로 승격한다 | none | none |
| POL-0085-R38 | deprecated된 인증 없는 `/sys/generate-root/*` 엔드포인트 | 허용: 임시 loopback 전용 listener에서 명시적으로 승인된 break-glass 예외로만 재활성화한다 | 수동 | none |
| POL-0085-R39 | 위 break-glass 예외 | 필수: 동일한 데이터 볼륨과 seal 설정을 유지한다 | none | none |
| POL-0085-R40 | 위 break-glass 예외 | 금지: 기본적으로 스냅샷을 restore한다 | none | none |
| POL-0085-R41 | 위 break-glass 예외 | 필수: native OIDC 관리가 검증되면 즉시 제거하고 복구된 root 토큰의 폐기로 끝낸다 | none | none |
| POL-0085-R42 | 런타임 고정값 | 필수: [Implementation](../../../../infra/03-security/openbao/docker-compose.yml)과 [version projection](../../../../infra/tech-stack.versions.json)이 소유한다 | none | none |
| POL-0085-R43 | 두 서비스의 공통 자원 상한/변경 적용 | 필수: [POL-0006](../01.common/0006-infrastructure-optimization-governance.md)을 적용한다 | none | none |
| POL-0085-R44 | 버전 변경 | 필수: [POL-0086](../10.platform-and-backup/0086-dependency-version-management.md)을 적용한다 | none | none |
| POL-0085-R45 | Raft 상태/Agent bootstrap·output/offline custody | 필수: 서로 다른 보호 입력으로 보고 [POL-0021](../10.platform-and-backup/0021-backup-and-restore.md)의 OpenBao state-owner retention/암호화/복구 기준을 함께 적용한다 | none | none |
| POL-0085-R46 | renderer | 필수: renderer ACL에 선언된 7개 KV data 경로(Keycloak/Grafana/OAuth2 Proxy/Kafbat/Dozzle/Gatus/Airflow)와 각 metadata만 read한다 | none | none |
| POL-0085-R47 | unused template | 금지: 있다는 이유로 renderer 권한을 넓힌다 | none | none |
| POL-0085-R48 | Agent 재생성 | 금지: secret authority 복원으로 취급한다 | none | none |
| POL-0085-R49 | Raft upgrade 전 | 필수: backup과 독립 stateful recovery 계약 검토를 거친다 | none | none |
| POL-0085-R50 | data rollback | 금지: 승인된 격리 복원 없이 준비됐다고 표시한다 | none | none |
| POL-0085-R51 | 마지막 관리 접근이나 unseal/custody 자료 | 금지: 검증 전에 폐기한다 | none | none |
| POL-0085-R52 | 서비스/Agent 제거 | 필수: 소비자 이관/credential 폐기/보호 자료 보존을 각각 승인받아 수행한다 | 수동 | none |
| POL-0085-R53 | 서비스/Agent 제거 | 금지: `down -v`로 대체한다 | none | none |
| POL-0085-R54 | share/root/operator token | 필수: 숨김 입력/stdin/보호된 FD/tmpfs의 0600 파일/명령 하나에만 붙는 환경 변수로만 다룬다 | none | none |
| POL-0085-R55 | share/root/operator token | 금지: 명령 인자/셸 기록/화면 출력/OpenBao CLI token helper(영구 disk)에 둔다 | none | none |
| POL-0085-R56 | window에서 만든 임시 root | 필수: window 끝이나 중단 때 폐기한다 | none | none |
| POL-0085-R57 | server가 sealed라 임시 root를 폐기할 수 없을 때 | 필수: 그 root를 다시 만들 수 있는 custody 파일을 모두 지운다 | none | none |
| POL-0085-R58 | 다음 window | 필수: W1 직후 이전 root를 찾아 폐기한다 | none | none |
| POL-0085-R59 | 임시 root 정리 | 필수: 기록과 상관없이 매 window 실행한다 | none | none |
| POL-0085-R60 | server가 unsealed인데 새 OIDC 로그인이 되지 않을 때 | 필수: OIDC 접근부터 복구한다 | none | none |
| POL-0085-R61 | server가 unsealed인데 새 OIDC 로그인이 되지 않을 때 | 금지: root와 custody를 지우거나 마지막 관리 접근을 복구 수단 없이 버린다 | none | none |
| POL-0085-R62 | OIDC 장애로 남긴 root | 필수: OIDC를 고칠 때까지 최대 재부팅이나 다음 window까지만 owner가 tmpfs에 보관한다 | none | none |
| POL-0085-R63 | OIDC 장애로 남긴 root 보관 중 | 필수: Linger나 로그인 세션을 유지하고 기한 날짜를 값 없이 기록한다 | none | none |
| POL-0085-R64 | window에서 쓴 operator token | 필수: 폐기한다 | none | none |
| POL-0085-R65 | window에서 쓴 operator token | 금지: 값이나 accessor를 기록한다 | none | none |
| POL-0085-R66 | server가 sealed라 폐기할 수 없는 operator token | 허용: OIDC 최대 TTL(4시간) 안에 만료되게 두되 그 사실을 기록한다 | none | none |
| POL-0085-R67 | OIDC 장애로 root를 남길 때 | 허용: operator token 파일도 함께 남기고 OIDC 복구 뒤 폐기한다 | none | none |
| POL-0085-R68 | 정상 경로 | 필수: 내부 native TLS와 검증된 CA/SAN을 쓴다 | none | none |
| POL-0085-R69 | bootstrap key/CA trust | 금지: 해당 OpenBao에만 의존한다 | none | none |
| POL-0085-R70 | wrapping SecretID | 필수: creation path/짧은 TTL/1회 사용과 제한 role fetch/render version을 검증한다 | none | none |
| POL-0085-R71 | sink 존재 | 금지: readiness로 취급한다 | none | none |
| POL-0085-R72 | Agent | 금지: Docker socket을 주거나 무제한 restart로 인증 실패를 숨긴다 | none | none |
| POL-0085-R73 | audit | 필수: config-owned HMAC file audit를 유지한다 | none | none |
| POL-0085-R74 | 모든 필수 audit backend 실패 시 | 필수: 업무 요청의 실패/지연을 수용한다 | none | none |
| POL-0085-R75 | health 응답 | 금지: audit 증거로 취급한다 | none | none |
| POL-0085-R76 | audit | 금지: 비활성화로 성공시킨다 | none | none |
| POL-0085-R77 | audit 운영 | 필수: 실제 filesystem 용량/rotation owner·schedule·보존/실패 알림을 HOME에서 검증한다 | none | none |
| POL-0085-R78 | audit rotation | 필수: host logrotate 규칙(`/etc/logrotate.d/openbao`)과 기존 `logrotate.timer`의 시간 단위 drop-in이 맡는다 | none | none |
| POL-0085-R79 | audit 회전 실패·중단 | 필수: `HostLogrotateFailed`·`HostLogrotateNotRunning` 경보를 유지한다 | none | none |
| POL-0085-R80 | 기존 single-file custody 예외 | 필수: 미해결 상태로 보존한다 | none | none |
| POL-0085-R81 | P01 격리 시험 | 금지: single-file custody 예외를 종료하거나 HOME 복구 자료를 만들어낸다 | none | none |
| POL-0085-R82 | P06 확대 | 허용: 실제 cold boot/RUN-0105 5단계 custody 기록/선정 snapshot 복구 수용 이후에만 한다 | none | RUN-0105 5단계 custody 기록 |
| POL-0085-R83 | 미사용 SecretID 만료 결함(GHSA-7m59-mp95-w6ph) | 금지: TTL/wrapping/1회 사용 선언으로 해결됐다고 간주한다 | none | none |
| POL-0085-R84 | 미사용 SecretID 만료 결함 | 금지: 수정 버전 검증과 HOME gate 전에 배포나 P06 확대를 한다 | none | none |
| POL-0085-R85 | 미사용 SecretID 만료 결함 | 필수: 미사용 발급의 명시적 폐기와 거부를 별도로 확인한다 | none | none |
| POL-0085-R86 | v3 issuer의 새 renderer issuance | 필수: `schema_version: 3` journal과 `issuance_id`를 쓰고 `issuance_id`와 legacy `nonce`를 동일하게 한다 | none | none |
| POL-0085-R87 | v3 accessor metadata | 필수: `issuance_schema: "3"`/`issuance_id`/`sec01_nonce`를 모두 포함하고 두 identity 값을 일치시킨다 | none | none |
| POL-0085-R88 | v1 journal과 anchor의 version 없는 역사적 정확한 형태와 v2 형태 | 필수: 호환 대상으로 보존한다 | none | none |
| POL-0085-R89 | 이전 발급 정합화 | 허용: journal과 활성 anchor의 version/identity가 정확히 같고 accessor metadata가 해당 journal version에서 유도한 전체 metadata와 정확히 같은 경우만 한다 | none | none |
| POL-0085-R90 | cross-version 조합/alias 불일치/복수 accessor | 필수: accessor 폐기 전에 차단한다 | none | none |
| POL-0085-R91 | 이전 발급을 정합화한 실행 | 금지: 같은 실행에서 새 SecretID를 발급한다 | none | none |
| POL-0085-R92 | HOME 적용 | 금지: HOME의 credential/custody/snapshot/recovery 실제 입력이 확정되기 전에 적용한다 | none | none |
| POL-0085-R93 | catalog와 schema | 필수: 공개 분류/보존 계약의 단일 원천으로 둔다 | none | none |
| POL-0085-R94 | catalog 내용 | 금지: 값/값의 hash/token/실제 KV payload를 넣거나 같은 ID를 별도 inventory로 복제한다 | none | none |
| POL-0085-R95 | `source_recorded_at` | 금지: runtime 증거 날짜로 승격한다 | none | none |
| POL-0085-R96 | destination plan 기본값 | 필수: `BLOCKED_P01`이며 mount/field/UID/GID/mode는 null이다 | none | none |
| POL-0085-R97 | `DEPLOYED` | 허용: delivered lane이 `CONFIRMED`인 `IMPLEMENT` 항목에만 쓴다 | none | none |
| POL-0085-R98 | `DEPLOYED` 항목 | 필수: 실제 mount/KV path/field/출력 UID·GID/mode와 delivery `openbao_agent`를 기록한다 | none | none |
| POL-0085-R99 | ACL/reload/restart/rotation | 필수: `DEPLOYED`에서도 `BLOCKED_P01`로 둔다 | none | none |
| POL-0085-R100 | `BLOCKED_P01` 변경 | 필수: 해당 소비자/신원/경로와 복구 경계를 후속 검토한다 | 수동 | none |
| POL-0085-R101 | `CONFIRMED` lane의 증거 pointer | 금지: 실제 소비/이관/rotation/복구를 별도로 확인하지 않은 수용의 근거로 쓴다 | none | none |
| POL-0085-R102 | canonical `COMM-002`와 alias `COMM-003`/crypto/bootstrap/recovery/LAB/unknown/migrated/retired 또는 이미 observed/consumed인 항목 | 필수: 재생성을 거부한다 | none | none |
| POL-0085-R103 | alias | 금지: 별도 credential/파일 생성/KV 경로를 만든다 | none | none |
| POL-0085-R104 | COMM-003 실제 폐기 | 필수: SMTP01만 실행한다 | none | none |
| POL-0085-R105 | COMM-003 폐기 | 금지: PG-020의 초기화/복구 보존 판정을 변경한다 | none | none |
| POL-0085-R106 | `UNUSED_DELETE` | 금지: source/runtime/jobs/backup·restore/external 소비자와 복구 증거를 확인하기 전에 삭제 승인으로 취급한다 | none | none |
| POL-0085-R107 | CLI 입력 | 필수: 네 추적 공개 파일로 한정한다 | none | none |
| POL-0085-R108 | `render` | 필수: operator-owned 경로와 regular/single-link README 및 no-follow 조건을 충족한 `.agent-work/p02-views`의 네 공개 출력만 갱신한다 | none | none |
| POL-0085-R109 | `render` | 금지: private metadata/환경/KV/HOME 또는 기존 공개 원본을 덮어쓴다 | none | none |
| POL-0085-R110 | CLN이나 비참여 writer의 동시 쓰기 | 필수: 중지를 별도로 확인한다 | none | none |
| POL-0085-R111 | staging 일치/비활성 profile/traffic zero/source search zero | 금지: 실제 consumer zero 또는 운영 수용 증거로 보고한다 | none | none |
| POL-0085-R112 | 항상 | 필수: OpenBao를 단일 node 통합 Raft(HA 아님)로 운영하고 다중 node Raft HA·auto-unseal·원격 audit sink는 별도 결정 없이 현재 구성으로 기술하거나 도입하지 않는다 | none | none |
| POL-0085-R113 | 항상 | 금지: Vault나 `vault-agent`를 secret 저장·렌더 경로로 다시 도입한다 | none | none |
| POL-0085-R114 | 항상 | 필수: 원 secret(OpenBao KV v2), Agent 렌더 결과, 운영 비밀(unseal share·root token·CA key·backup/R2 자격 증명)을 서로 다른 접근 경계로 다룬다 | none | none |
| POL-0085-R115 | backup 암호·R2 자격 증명·Cloudflare 계정 복구 | 금지: 일반 OpenBao consumer 이관 대상으로 취급한다(catalog `bootstrap_external`) | none | none |
| POL-0085-R116 | seal 방식 | 필수: 수동 Shamir를 유지하고 아래 재검토 조건이 생길 때만 별도 결정으로 다시 검토한다 | 수동 | none |
| POL-0085-R117 | OpenBao native TLS | 필수: 공유 root 하나로 loopback, 내부 network, Traefik backend 세 경로의 이름과 CA를 검증하고 server 인증서 SAN은 `DNS:openbao`와 `IP:127.0.0.1`만 쓴다 | `native-tls-probes.sh tls`(window) | probe 출력 |
| POL-0085-R118 | server 인증서와 root 인증서의 만료 | 필수: 남은 기간이 server 30일, root 180일보다 짧아지기 전에 회전을 계획한다 | `check-tls-material.sh`, 경보 `OpenBaoServerCertificateExpiringSoon`·`OpenBaoRootCertificateExpiringSoon`·`OpenBaoRootExpiryMetricMissing` | preflight와 경보 |
| POL-0085-R119 | server 인증서 회전 | 필수: staging에서 preflight를 통과한 자료만 설치한다 | `issue-server-cert.sh install-staged` | Task 기록 |
| POL-0085-R120 | server 시작 점검 | 필수: 파일 존재만 확인하고 날짜는 preflight와 경보가 맡는다 | `NativeTlsContractTests` | 테스트 결과 |
| POL-0085-R121 | client 인증서(mTLS) | 금지: 별도 결정 없이 요구한다 | none | none |
| POL-0085-R122 | Gatus의 OpenBao endpoint | 필수: 공개 CA와 공유 root를 합친 신뢰 파일을 유지하고 두 Gatus 설정을 같게 둔다 | Gatus 설정 테스트 | 테스트 결과 |
| POL-0085-R123 | custody나 operator token을 tmpfs에 두는 maintenance window | 필수: window를 여는 동안 host swap을 끄고, custody 정리가 끝난 뒤 다시 켠다 | none | window Task 기록 |

unseal/recovery 자료는 오프라인으로 유지한다. token, role_id, secret_id 또는 렌더링된
파일을 절대 로깅하지 않는다. 현재 서버 health는 unsealed 상태만 허용한다. Agent
health만으로는 새 인증·출력 갱신과 secret 전달을 증명할 수 없다. 기존 애플리케이션 Docker Secret은 Agent
출력으로 자동 대체되지 않는다.

사람이 하는 일반 관리 작업은 Keycloak을 backend로 하는 OpenBao native OIDC를 통해
발급된 non-root OpenBao 토큰을 사용해야 한다. 승인된 HOME 바인딩은 Keycloak 그룹
`/openbao-admins`, role `home-admin`, OpenBao OIDC client `home-openbao`, OpenBao
operator policy `hy-home-operator`다. 사람 토큰의 policy TTL은 유한해야 한다. OpenBao
UI 앞의 Gateway SSO는 HTTP 접근 제어일 뿐이며 OpenBao native OIDC 인가를 대체하지
않는다.

#### Topology and secret layers

OpenBao는 단일 node 통합 Raft(`openbao-node1`)이며 HA가 아니다. server가 멈추거나 sealed이면
새 render가 멈추고, 이미 렌더된 파일만 남는다. 다중 node Raft HA, auto-unseal, 원격 audit sink는
현재 구성이 아니며 별도 결정 없이 도입하거나 현재 구성으로 기술하지 않는다. 폐기된 Vault와
`vault-agent`는 다시 도입하지 않는다.

세 층을 서로 다른 접근 경계로 둔다. 원 secret은 OpenBao KV v2에 있고, `openbao-agent`는 AppRole로
인증해 `agent.hcl`이 선택한 승인 template만 `/openbao/out/<consumer>/`(host
`${DEFAULT_SECURITY_DIR}/openbao/out`)에 렌더한다. unseal share, root token, TLS CA key, backup 암호와
R2·Cloudflare 계정 자격 증명은 OpenBao 밖의 운영 비밀이다. catalog는 BKP 항목을
`bootstrap_external`로 두므로 이들은 일반 OpenBao consumer 이관 대상이 아니며, 복구가 OpenBao에
의존하지 않도록 독립 custody에 둔다. Gateway(Traefik)는 UI route의 외부 TLS와 라우팅만 맡고 내부
secret lifecycle을 소유하지 않는다. 서버·Agent health와 실제 render 결과는 별개 증거다.

#### OpenBao를 secret 관리 서비스로 둔 이유

platform의 secret 관리 서비스는 OpenBao 하나이고, 소비자 secret을 파일로 렌더하는 HOME 구현은
`openbao-agent`다. Vault와 `vault-agent`는 퇴역한 Spec에서 제거했다. Vault 대신 OpenBao를 고른
이유는 기록되어 있지 않다. 소유자 `@buenhyden`이 2026-10-29부터 적용한 결정이다.

| 선택 | 결과 | 이유 |
| --- | --- | --- |
| OpenBao와 `openbao-agent` | 채택 | Vault와 `vault-agent`를 제거한 뒤의 HOME 구현이다 |
| 단일 node 통합 Raft | 채택 | 단일 node를 고른 이유는 기록되어 있지 않다. 대가는 server가 멈추거나 sealed이면 새 render가 멈추고, sealed 재시작에는 독립 unseal custody가 필요한 것이다 |
| 다중 node Raft HA | 거절 | 비목표다. 이유는 기록되어 있지 않다 |

다시 볼 때: cluster 확장을 검토할 때. failure domain 근거를 갖춘 별도 설계와 승인된
요구사항 변경이 필요하다.

#### 수동 Shamir unseal을 유지하는 이유

unseal 방식은 수동 Shamir(share 3개, threshold 2)다. Compose의 `BAO_LOCAL_CONFIG`에는 `seal`
stanza가 없어, 재부팅이나 재시작 뒤 OpenBao는 sealed로 올라오고 owner가 직접 unseal과 SecretID
전달을 한다. auto-unseal만으로는 무인 재부팅이 되지 않는다. Agent는 SecretID 파일을 읽은 뒤
지우고(`remove_secret_id_file_after_reading = true`) SecretID는 1회용이므로, Agent 재시작마다
owner가 새 SecretID를 전달해야 한다. unseal 자료가 같은 host에 있으면 auto-unseal은 보안 경계가
아니라 편의다. 새 외부 의존이 복구 경로를 막아서도 안 된다. Shamir에서 auto-unseal로 옮기면
share가 unseal에 쓸 수 없는 recovery key가 되어 되돌리기 어렵다. 소유자 `@buenhyden`이
2026-12-22부터 적용한 결정이며, 같은 선택을 했던 2026-09-25 결정을 대신한다.

| 선택 | 결과 | 이유 |
| --- | --- | --- |
| 수동 Shamir | 채택 | 변경과 새 의존이 없고 seal key가 container에 없다. 대가는 재부팅마다 owner가 필요하고 share 3개가 한 파일에 있는 것이다 |
| 다른 장치의 두 번째 OpenBao(Transit) | 거절 | 두 번째 server에도 unseal 문제가 있고 그 server가 멈추면 이 server가 시작하지 못한다. 이 규모에서는 새 가용성 의존의 비용이 이득보다 크다 |
| Cloud KMS | 거절 | internet이나 KMS 없이는 시작하지 못하고 host에 자격 증명이 필요하다. 2.7부터는 외부 plugin을 고정하고 갱신해야 한다 |
| 같은 host의 Static Key | 거절 | key가 container에 mount되고 snapshot과 key가 한 backup에 있으면 store가 열린다. 보안 이득 없이 노출만 늘며, OpenBao도 다른 신뢰 원천이 있을 때만 권한다 |
| PKCS#11 또는 KMIP(HSM·key server) | 거절 | HOME에 그런 장치가 없고 software token은 Static Key보다 낫지 않다 |

KMS·Transit·HSM 도입은 구현 지시가 아니다. version upgrade만으로는 이 결정을 다시 열지 않는다.
2.7의 seal plugin 전환은 Shamir에 영향이 없다. seal 전환에는 새 결정, 보호된 Raft snapshot, 격리
복구 리허설이 필요하고, [RUN-0085](../../03.runbooks/04.security-and-secrets/0085-openbao.md)의
generate-root·break-glass 절차, SEC-003 설명, [POL-0021](../10.platform-and-backup/0021-backup-and-restore.md)의
OpenBao 행을 함께 갱신해야 한다. auto-unseal은 수동 unseal을 요구하는
REQ-0003-FR-0003의 변경도 먼저 승인받아야 한다.

다시 볼 때: 다음 중 먼저 생기는 것이다. owner 부재 중 계획 밖 재부팅이나 정전으로 OpenBao가
24시간 넘게 sealed로 남음, hy-home.k8s나 다른 서비스가 부팅 직후 OpenBao를 요구하게 됨,
offsite 제공자가 KMS를 제공하는 곳으로 바뀜, OpenBao release가 Shamir unseal을 없애거나 폐기 예고함.

#### Native TLS 신뢰 계약을 이렇게 정한 이유

bootstrap trust와 server key는 그것이 보호하는 store에 의존하지 않고, 발급은 root key를 기록된
custody에 둔 채 재현할 수 있어야 하며, 만료는 window를 계획할 만큼 일찍 알아야 한다. single-host
HOME에 새 상시 서비스를 늘리지 않고, 동작하던 신뢰 경로는 빈틈이 있는 곳만 바꾼다. 소유자
`@buenhyden`이 2026-12-17에 결정했고 2026-12-21에 구현을 검증했다.

| 선택 | 결과 | 이유 |
| --- | --- | --- |
| host의 offline script가 공유 root로 1년 server 인증서 발급 | 채택 | 재현할 수 있고 custody 변경과 새 서비스가 없다. store를 호출하지 않는다 |
| 수동 발급 | 거절 | 재현할 수 없다 |
| OpenBao 전용 CA | 거절 | store 침해를 다른 endpoint와 분리하지만 custody 변경, 새 custody 기록, 소비자 5곳 전환이 필요하다 |
| step-ca 같은 CA 서비스 | 거절 | 갱신은 자동이지만 자체 bootstrap trust가 있는 상태 저장 서비스가 하나 늘어난다 |
| 공유 root 하나와 세 신뢰 경로 | 채택 | 동작하던 상태와 같고 port를 게시하지 않는다. 대가는 root key가 새면 모든 내부 endpoint를 사칭할 수 있는 것이며, custody에서 이미 받아들인 위험이다 |
| native endpoint 하나로 통합 | 거절 | port를 게시하거나 FQDN SAN을 더해야 하고 고정 helper code를 바꿔야 한다 |
| Agent metrics 평문 HTTP | 채택(예외) | 바꿀 것이 없다. 대가는 내부 network의 평문이며 종료 조건은 Exceptions가 소유한다 |
| Agent HTTPS | 거절 | 발급하고 회전할 인증서가 하나 늘어난다 |
| mTLS 없음 | 채택 | client 인증서를 관리하지 않는다. client 인증은 token과 policy에만 기댄다 |
| mTLS | 보류 | 전송 신원은 강해지지만 모든 client에 인증서가 필요하다 |

server 시작 점검이 파일 존재만 보는 것은 자체 image에 인증서 날짜를 offline으로 읽는 도구가 없기
때문이다. 그래서 계획 밖 재시작은 날짜 검사에 걸리지 않고, 만료는 window preflight와 경보가
알린다. 공유 root(2036-09-16 만료)를 바꾸려면 모든 소비자와 edge가 두 root를 함께 믿는 중첩 기간이
필요하고, `owner-window.sh`에 고정한 root hash와
`p01-bootstrap.sh` manifest의 `owner-window.sh` hash도 함께 바뀐다. `protected-*.py` helper는
root hash를 인자로 받으므로 바꾸지 않는다.

다시 볼 때: 공유 root 교체를 계획할 때(별도 결정). mTLS는 host 밖 소비자가 추가될 때.

#### Prometheus Metrics Credential

Prometheus는 전용 service token으로 `sys/metrics`에 인증해야 하며, 그 유일한 service
policy는 추적되는 `infra/03-security/openbao/config/policies/prometheus.hcl`이다. 이
policy는 `sys/metrics`에 대한 `read`만 부여한다. 토큰은 수동으로 발급해
`secrets/security/openbao/openbao_token.txt`에 저장하고 Prometheus만 마운트하며 유한한 만료
전에 회전한다. 인증 없는 metrics를 활성화하거나 root, human operator, renderer AppRole,
renderer sink 토큰을 재사용하지 않는다.

policy 적용, 토큰 발급/폐기, 파일 작성, Prometheus 재생성은 별도로 승인된 유지보수
기록이 필요한 실제 credential/runtime 변경이다. 추적되는 policy, Compose, scrape 설정은
소스 계약만 증명한다.

#### hy-home.k8s Kubernetes Auth

hy-home.k8s 클러스터는 `kubernetes` auth method로 인증한다. External Secrets service
account (`external-secrets`, namespace `external-secrets`, audience `vault`)만 role
`eso-read-platform`을 통해 로그인할 수 있으며, 그 policy는 `secret/platform/{argocd,postgres-app,notifications,prometheus-api,grafana-api,k8s-otlp}`의
정확한 KV v2 data/metadata 경로만 읽는다. wildcard, list, create/update/delete/sudo를
부여하지 않는다. 클러스터 부트스트랩 토큰은 오직
`k8s-bootstrap` 토큰 role에서 나온다: orphan, 2시간 TTL, policy `k8s-bootstrap`
(`platform/argocd` 읽기). OIDC operator는 클러스터 재구축마다 `auth/kubernetes/config`를
갱신하고 이 토큰을 발급할 수 있다. method 활성화, policy/role 작성, KV 항목 작성에는
승인된 root 세션이 필요하다. 클러스터가 도달할 수 있도록 OpenBao Traefik route는 SSO나
IP allowlist 없이 유지한다.

이 여섯 경로는 [추적 ACL](../../../../infra/03-security/openbao/config/policies/eso-read-platform.hcl)의
범위이며 사람이 쓰는 operator의 create/update 권한과 구분한다. 기존 세 경로 설명
이후 owner-authored 변경 `e3d811870`과 `5fb725b2a`(2026-09-23)가 Prometheus와
Kiali Grafana 읽기를 추가했고, 완료된 퇴역한 Spec Task의
해당 경로·통합/merge 기록과 2026-09-24 owner 완료 결정이
그 제한된 추가의 역사적 근거다. 2026-12-02 운영자 결정으로 `k8s-otlp` 읽기를 추가했다
([Alloy README](../../../../infra/06-observability/alloy/README.md)). 이 교정은 임의 권한 확대를 허용하지 않는다.
ESO 주체가 침해되면 이 여섯 항목에 대한 읽기가 함께 영향을 받으므로 exact
service-account/namespace/audience 바인딩을 유지한다. 실제 설치된 정책·role과
경로 밖 거부는 별도 검증하며 source나 문자열 하드닝 통과로 증명하지 않는다.

Root 토큰은 bootstrap, break-glass, 그리고 아래 유지보수 window의 임시 root(W1c·W2·W7과 이전 root 정리) 용도로만 사용한다. 다음 사항이 모두 동일한 유지보수
기록 안에서 검증되기 전에는 마지막으로 사용 가능한 root 토큰을 폐기하지 않는다: human
OIDC 로그인이 성공한다, 결과로 나온 OpenBao 토큰이 기대한 non-root policy를 가진다,
AppRole renderer 접근이 여전히 [renderer ACL](../../../../infra/03-security/openbao/config/policies/renderer.hcl)에 선언된 7개 소비자 KV data와 해당 metadata 경로만 읽는다, 배포된 OpenBao 버전의 root
recovery 방법이 문서화되어 있다. 그 뒤 root를 폐기하고 거부 결과를 같은 기록에 남긴다.

Authority에 문서화된 upstream OpenBao 릴리스 라인은 `operator generate-root`에
대해 인증된 `/sys/generate-root-token` 엔드포인트를 사용한다. 권한 있는 사람이나 root
토큰이 남아 있지 않을 때, Agent read-only 토큰을 root-generation 엔드포인트 호출로
승격해서는 안 된다. deprecated된 인증 없는 `/sys/generate-root/*` 엔드포인트는 2.5.3부터
기본적으로 비활성화되어 있으며 <!-- runtime-version-exception: history — unauthenticated root generation was disabled upstream to close a recovery-path security exposure --> 임시 loopback 전용
listener에서 명시적으로 승인된 break-glass 예외로만 다시 활성화할 수 있다. 이 예외는
동일한 데이터 볼륨과 seal 설정을 유지해야 하고 기본적으로 스냅샷을 restore해서는 안
되며 native OIDC 관리가 검증되면 즉시 제거해야 하고 복구된 root 토큰의 폐기로
끝나야 한다.

[Implementation](../../../../infra/03-security/openbao/docker-compose.yml)과
[version projection](../../../../infra/tech-stack.versions.json)이 런타임 고정값을 소유한다.

#### Persistence, limits and removal

두 서비스의 공통 자원 상한·변경 적용은 [POL-0006](../01.common/0006-infrastructure-optimization-governance.md),
버전 변경은 [POL-0086](../10.platform-and-backup/0086-dependency-version-management.md)을 적용한다.
Raft 상태와 Agent bootstrap/output, offline custody는 서로 다른 보호 입력이며
[POL-0021](../10.platform-and-backup/0021-backup-and-restore.md)의 OpenBao state-owner retention·암호화·복구
기준을 함께 적용한다. renderer는 renderer ACL에 선언된 7개 KV data 경로(Keycloak, Grafana, OAuth2 Proxy, Kafbat, Dozzle, Gatus, Airflow)와 각 metadata만 read하며 unused template가
있다는 이유로 권한을 넓히지 않는다. Agent 재생성은 secret authority 복원이 아니다.

Raft upgrade 전 backup과 독립 stateful recovery 계약 검토가 필요하다. 승인된
격리 복원 없이 data rollback을 준비됐다고 표시하지 않는다. 마지막 관리 접근이나
unseal/custody 자료를 검증 전에 폐기하지 않는다. 서비스·Agent 제거는 소비자 이관,
credential 폐기와 보호 자료 보존을 각각 승인받아 수행하며 `down -v`로 대체하지 않는다.

#### Maintenance window credential handling

HOME 유지보수 window(절차는 RUN-0105; 퇴역한 Spec이 도입했고 삭제됨)는 아래 규칙을 따른다.

- share·root·operator token은 숨김 입력, stdin, 보호된 FD, tmpfs의 0600 파일, 또는 명령 하나에만
  붙는 환경 변수(`BAO_TOKEN="$(cat …)"`와 이름만 넘기는 `docker compose exec -e BAO_TOKEN`)로만
  다룬다. 명령 인자, 셸 기록, 화면 출력, OpenBao CLI token helper(영구 disk)에 두지 않는다.
  container 안 process 환경의 노출은 아래 UID 100 잔여 위험이 다룬다.
- window에서 만든 임시 root는 window 끝이나 중단 때 폐기한다. server가 sealed라 폐기할 수 없으면
  그 root를 다시 만들 수 있는 custody 파일을 모두 지우고, 다음 window가 W1 직후 이전 root를 찾아
  폐기한다. 이 정리는 기록과 상관없이 매 window 실행한다.
- server가 unsealed인데 새 OIDC 로그인이 되지 않으면 root와 custody를 지우지 않고 OIDC 접근부터
  복구한다. 마지막 관리 접근을 복구 수단 없이 버리지 않는다. 이렇게 남긴 root는 OIDC를 고칠
  때까지, 최대 재부팅이나 다음 window까지만 owner가 tmpfs에 보관하며, 그동안 Linger나 로그인
  세션을 유지하고 기한 날짜를 값 없이 기록한다.
- window에서 쓴 operator token은 폐기하고, 값이나 accessor는 기록하지 않는다. 예외는 둘이다.
  server가 sealed라 폐기할 수 없는 token은 OIDC 최대 TTL(4시간) 안에 만료되며 그 사실을 기록한다.
  위 OIDC 장애로 root를 남길 때는 operator token 파일도 함께 남기고 OIDC 복구 뒤 폐기한다.

#### P01 Native Trust and Audit Gate

정상 경로는 내부 native TLS와 검증된 CA/SAN이다. 세 신뢰 경로는 loopback CLI, 내부 network의
client(Agent·Prometheus·Gatus), Traefik backend이며 모두 공유 root 하나를 믿는다. gateway의 외부 인증서는 같은 root를 쓰지만
Traefik이 소유한다. 단일 label 이름 `openbao`는 공개 CA가 발급할 수 없어 Gatus는 합친 신뢰 파일을 쓴다. TLS 자료
디렉터리는 일일 backup에 들어가지 않으며, 잃으면 root로 다시 발급한다. 근거는
[위 결정](#native-tls-신뢰-계약을-이렇게-정한-이유)이고 회전 절차는
[RUN-0105](../../03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#server-certificate-rotation)다.
bootstrap key/CA trust는 해당
OpenBao에만 의존하지 않는다. wrapping SecretID의 creation path·짧은 TTL·1회 사용과
제한 role fetch/render version을 검증하며 sink 존재는 readiness가 아니다. Agent에
Docker socket을 주거나 무제한 restart로 인증 실패를 숨기지 않는다.

config-owned HMAC file audit를 유지하며 모든 필수 backend 실패 시 업무 요청의
실패/지연을 수용한다. health 응답은 audit 증거가 아니며 audit 비활성화로 성공시키지
않는다. 실제 filesystem 용량, rotation owner/schedule/보존, 실패 알림을 HOME에서
검증해야 한다. rotation은 host logrotate 규칙(`/etc/logrotate.d/openbao`)과 기존
`logrotate.timer`의 시간 단위 drop-in이 맡는다. 회전 실패와 중단은
`HostLogrotateFailed`와 `HostLogrotateNotRunning` 경보가 알린다. 이 경보의 HOME 적용 여부는 별도로 확인한다. 기존 single-file custody 예외는 미해결 상태로 보존한다. P01 격리 시험은
그 예외를 종료하거나 HOME 복구 자료를 만들어내지 않는다. P06 확대는 실제 cold boot·
RUN-0105 5단계 custody 기록·선정 snapshot 복구 수용 이후만 허용한다.

고정 runtime의 미사용 SecretID 만료 결함(GHSA-7m59-mp95-w6ph)은 TTL·wrapping·1회 사용 선언으로
해결됐다고 간주하지 않는다. 수정 버전 검증과 HOME gate 전에는 배포·P06 확대를 보류하며,
미사용 발급의 명시적 폐기와 거부를 별도로 확인한다. 상세 근거는 RUN-0105의 [Current candidate and preserved residual](../../03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#current-candidate-and-preserved-residual)을 따른다.

#### Versioned issuance identity control

새 renderer issuance는 `schema_version: 3` journal과 `issuance_id`를 사용하며,
`issuance_id`와 legacy `nonce`는 동일해야 한다. v3 accessor metadata는
`issuance_schema: "3"`, `issuance_id`, `sec01_nonce`를 모두 포함하고 두 identity 값을
일치시켜야 한다. v1 journal과 anchor의 version 없는 역사적 정확한 형태와 v2 형태는 호환 대상으로
보존한다.

journal과 활성 anchor의 version·identity가 정확히 같고, accessor metadata가 해당 journal
version에서 유도한 전체 metadata와 정확히 같은 경우만 정합화할 수 있다. completion witness는
중단된 정리의 복구를 허용하는 별도 기록이다. cross-version 조합, alias 불일치, 복수 accessor는
accessor 폐기 전에 차단한다. 이전 발급을 정합화한 같은 실행은 새 SecretID를 발급하지 않는다.
이 통제는 HOME의 credential, custody, snapshot 또는 recovery 수용을 증명하지 않으며 해당 실제
입력이 확정될 때까지 HOME 적용을 금지한다.

#### P02 공개 catalog 통제

catalog와 schema는 공개 분류·보존 계약의 단일 원천이다. 값·값의 hash·token·실제 KV
payload를 넣거나 같은 ID를 별도 inventory로 복제하지 않는다. `source_recorded_at`은
공개 원본의 기록 날짜이며 runtime 증거 날짜로 승격하지 않는다.

destination plan의 기본값은 `BLOCKED_P01`이며 mount·field·UID/GID·mode는 null이다.
`DEPLOYED`는 delivered lane이 `CONFIRMED`인 `IMPLEMENT` 항목에만 허용하며 실제 mount·
KV path·field·출력 UID/GID·mode와 delivery `openbao_agent`를 기록한다. ACL·reload·
restart·rotation은 그때도 `BLOCKED_P01`이다. 이를 바꾸려면 해당 소비자·신원·경로와
복구 경계를 후속 검토해야 한다. `CONFIRMED` lane의 증거 pointer는 구조적 기록일 뿐,
실제 소비·이관·rotation·복구를 별도로 확인하지 않은 수용을 허용하지 않는다.

canonical `COMM-002`와 alias `COMM-003`, crypto/bootstrap/recovery/LAB/unknown/migrated/
retired 또는 이미 observed/consumed인 항목의 재생성을 거부한다. alias는 별도 credential,
파일 생성 또는 KV 경로를 만들 수 없다. COMM-003 실제 폐기는 SMTP01만 실행하며,
PG-020의 초기화·복구 보존 판정을 변경하지 않는다. `UNUSED_DELETE`도 source, runtime,
jobs, backup/restore, external 소비자와 복구 증거를 확인하기 전에는 삭제 승인이 아니다.

CLI 입력은 네 추적 공개 파일로 한정한다. `render`는 operator-owned 경로와 regular,
single-link README 및 no-follow 조건을 충족한 `.agent-work/p02-views`의 네 공개 출력만
갱신한다. private metadata·환경·KV·HOME 또는 기존 공개 원본을 덮어쓰지 않는다.
상속 lock은 참여하는 협력 writer의 경계이므로 CLN이나 비참여 writer의 동시 쓰기 중지는
별도로 확인한다. staging 일치·비활성 profile·traffic zero·source search zero를 실제
consumer zero 또는 운영 수용 증거로 보고하지 않는다.

### Exceptions

owner @buenhyden은 모든 편차 전에 범위, 위험, 만료, 종료 조건을 기록해야 한다. 정적
설정은 실제 backup이나 recovery의 증거가 아니다.

임시 인증 없는 generate-root recovery로 승인되는 유일한 형태는 대체 root 토큰을
생성하고 정상적인 OIDC administrator 경로를 확립하는 데 필요한 기간 동안
`disable_unauthed_generate_root_endpoints = false`로 설정된 loopback 전용 listener다.
이 설정은 public이나 gateway listener에서는 금지되며 steady-state 설정에 남아 있을 수
없다.

Agent metrics 평문 HTTP는 2026-12-17 owner 결정([근거](#native-tls-신뢰-계약을-이렇게-정한-이유))에 따른 기록된 편차다.
범위: `openbao-agent`의 `metrics_only` listener(8100)만이며, 게시하지 않은 내부 network에서
Prometheus만 수집하고 secret 값을 내보내지 않는다. 위험: 같은 내부 network의 다른 주체가
metrics를 읽거나 위조할 수 있다. 2026-12-21 확인: listener는 여전히 `metrics_only` 8100이고 host에 게시되지 않는다. 만료: 매년 server 인증서
회전 때 다시 검토한다(다음 회전 기한 2027-11-17). 종료 조건:
listener를 게시하거나 host 밖 수집기를 추가하면 예외가 끝나고 그 listener에 TLS를 적용한다.

#### Existing custody decision and missing closure

기존 owner 결정(2026-09-22)은 share3개를 `secrets/security/openbao/openbao_unseal_keys.txt`
한 파일에 함께 보관한다. 파일은0600, Git-ignored, 컨테이너에 mount하지 않으며
private registry는 SEC-003 placeholder만 보관한다. 이 파일은 유일한 사본이 아니다.
host Restic 저장소(BKP-002로 암호화)는 `secrets/` 전체를 담고, `restic-offsite`가 그
저장소를 R2(BKP-003으로 암호화)로 복사한다. 그 사본은 owner가 `forget-prune`이나 별도
승인된 삭제로 지울 때까지 남는다(R2 bucket lock 30일).
unseal 방식과 그 재검토 조건은
[수동 Shamir unseal을 유지하는 이유](#수동-shamir-unseal을-유지하는-이유)가 소유한다.

이는 분리 custody의 기존 명시적 예외다. 파일을 읽는 한 주체, BKP-003과 R2 읽기 권한을
함께 가진 한 주체, BKP-002와 local host 저장소를 가진 한 주체가 unseal threshold를 충족할
수 있다. 2026-10-14 owner는 처음에 파일을 host 백업에서 빼고 rekey하며 share를 장소별로
나누기로 했다가, 같은 날 관리자가 1명인 운영에 맞춰 이를 거두고 host 중심
배치를 정했다. share와 CA key는 host `secrets/`와 owner의 host 보조 사본에 두고
host 백업에 포함한다. BKP-003·R2 자격 증명·BKP-002·Cloudflare 계정 접근과 secret이 아닌 R2
식별자만 owner가 관리하는 host 밖 장소(비밀번호 관리자 계정이나 별도 데스크탑)에 둔다. host를
잃어도 R2에서 모두 복구하려는 배치이지만(2026-12-17에 장소 A 값으로 R2 목록과 파일 1개 복원만 확인, 전체 복구는 미실행), 그 장소가 뚫리면 모든 secret과 share가 노출되고 off-host 사본을 지울 수도 있으며, host를 읽는 한 주체가 threshold를 넘는다. owner는 이 노출을
받아들였고 rekey는 하지 않는다(RUN-0105). 이 결정은 이 예외를 닫지 않는다. 이 문서는
결정을 기록할 뿐 그 실행이나 새 credential 처리, 이 결정을 넘는 예외 확대를 승인하지 않는다.
파일을 읽거나 이동하거나 share를 재발급해 이 문서 불일치를 자동 해결하지 않는다.

**위험 비례 재조정(2026-11-11 owner 결정).** 이 HOME은 관리자 1명의 개인 개발 서버다.
사설 LAN 주소(`192.168.0.13`·`.14`)에만 열려 있고, 인터넷 쪽 터널이나 공개 포트가 없다
(2026-11-11 host 관측. 공유기 포트포워딩이 없다는 것은 owner 진술이다). 이 전제에서 custody가
막는 실제 위험은 탈취가 아니라 host를 잃은 뒤 R2에서 복구하지 못하는 것이다. 그래서 다음과 같이 정한다.

1. **유효 기간.** custody 기록은 창마다 다시 받지 않는다. 마지막 owner-attested 기록은 아래
   변경 사건이 생기거나 반기 확인 기한이 지날 때까지 유효하다.
2. **변경 사건.** BKP-002~005나 Cloudflare 계정 접근의 회전·이동, unseal share의 rekey·재발급,
   CA key 교체, 장소 A의 변경·분실, 아래 노출 전제의 변경. 하나라도 생기면 다음 window 전에
   [1인 관리자 custody 절차](../../03.runbooks/04.security-and-secrets/0105-openbao-maintenance-window.md#1인-관리자-custody-절차)로
   새로 기록한다.
3. **확인 방법.** 반기마다(마지막 확인 뒤 6개월 안) host가 아닌 장치에서 장소 A의 값만으로
   R2 snapshot 목록을 받고 파일 하나를 복원한다. 진술만으로는 복구 가능성을 보이지 못하므로
   이 복원이 확인의 근거다.
4. **host 보조 사본**(`/home/hyunyoun/data/hy-home.secrets`)은 선택이다. 같은 disk에 있어 실수로
   지운 경우만 막고, 그 경우는 local Restic 백업으로도 복구된다. window의 진행 조건이 아니다.

**종료 조건.** 노출 전제가 바뀌면(인터넷 공개, 터널, 다른 사용자 계정 추가) 이 재조정은 끝나고,
custody 확인은 window마다 하는 방식으로 돌아간다. 이 예외 전체는 그 변경이나 2027-05-11 반기
검토 중 이른 때에 다시 판단한다. share 분리(threshold)는 1인 관리자 운영에서 효과가 없으므로
계속 예외로 둔다.

#### SEC01 image acceptance

owner는 SEC01에서 자체 빌드 OpenBao image의 잔여 위험(서명 없음,
CVE-2025-60876, GO-2026-5932 처분)을 받아들였다. 처음 수용한 manifest `46bf9b5c`(Go 1.27.2)는 <!-- runtime-version-exception: history — 교체 전 수용 image의 builder Go 버전이며 build-inputs.json이 현재 pin을 소유함 -->
2026-10-21 stable 조회에서 Go 1.27.3의 crypto/x509 수정(CVE-2026-111943)이 나와 교체됐고, owner는 같은
처분을 가진 교체 image manifest `a58fb110`(Go 1.27.3)을 같은 날 승인했다("이미지 교체 승인"). 교체 image의 재스캔(Grype DB 2026-10-20)도 CVE-2025-60876 Medium 3건과 GO-2026-5932 Unknown 1건만 보고했고, 두 항목의 처분은 바뀌지 않았다. <!-- runtime-version-exception: history — 승인 시점 교체 image의 builder Go 버전이며 build-inputs.json이 pin을 소유함 -->
2026-11-10에 image가 OpenBao v2.7.2 기반 r3 manifest `ef27a440`(Go 1.27.3, x/net 0.62.0, Alpine 3.24.4)으로 교체됐다. 재스캔(Grype DB 2026-11-10)은 Critical 0, High 1, Medium 5, Unknown 1이다. owner는 같은 날 fixed release가 없는 go-jose/v3 v3.0.5의 GHSA-mgcc-cww5-fp2q(High)와 GHSA-vvm8-gf78-28g4·GHSA-4w3g-jfj2-cw2q(Medium)의 잔여 위험을 수용했다("accept go-jose v3 residual risk"). go-jose/v3는 hashicorp/cap와 okta-sdk-golang을 통해 package 수준에서 도달하며 호출 수준 도달은 추적하지 않았다. 서명 없음, CVE-2025-60876, GO-2026-5932 처분은 그대로다. <!-- runtime-version-exception: history — 승인 시점 교체 image의 builder Go와 x/net 버전이며 build-inputs.json이 pin을 소유함 -->
2026-11-24에 image가 OpenBao v2.7.3 기반 r4 manifest `240e4a88`(Go 1.27.4, x/net 0.62.0, go-jose v4 4.1.9, Alpine 3.24.4, OpenSSL 3.5.9-r1)으로 교체됐다. v2.7.3이 r3에 없는 보안 수정(GHSA-fgmw-h9wp-wc7g, GHSA-h8fh-pmch-cjww)을 담아 r3로는 W4 gate가 실패했기 때문이다. 재스캔(Grype DB 2026-11-24)은 Critical 0, High 11, Medium 11이다. owner는 같은 날 Alpine 수정 package가 없는 OpenSSL 3.5.9의 High 5건(CVE-2026-107493, CVE-2026-107494, CVE-2026-121482, CVE-2026-124709, CVE-2026-84786)과 Medium 2건(CVE-2026-35190, CVE-2026-95690), fixed release가 없는 go-jose/v3 v3.0.5(GHSA-mgcc-cww5-fp2q High, GHSA-4w3g-jfj2-cw2q·GHSA-vvm8-gf78-28g4 Medium), otel sdk/trace v1.45.0의 GHSA-q7gw-24fr-5p69(Medium) 잔여 위험을 수용했다("Accept the remaining scan findings (the 5 OpenSSL CVEs and go-jose v3)", 이어 나머지 Medium도 수용). 서명 없음과 CVE-2025-60876 처분은 그대로다. OpenSSL·otel 수정 release가 나오면 이 수용도 끝나며 다음 image에서 다시 판단한다. <!-- runtime-version-exception: history — 승인 시점 교체 image의 builder Go와 module 버전이며 build-inputs.json이 pin을 소유함 -->
만료는 POL-0086에 따라 현재 보안 ledger, 최신·보안 gate의 새 결과, 최종 전달 head의 독립 검토가 수용된 때나 image 교체 중 이른 때다(서명·SBOM·scan 수용은 이와 별도). 서명 없음은 그 수용 뒤에도 남을 수 있으므로 그때 따로 판단한다. 이와
별도로, window 시작 7일 안의 stable 조회에서 이 image에 영향을 주는 보안 수정이 나오면 W4·W5
gate가 실패한다. 같은 window가 쓰는 Traefik·Prometheus image의 수용은 각 서비스 정책
([POL-0013](../02.gateway-and-networking/0013-traefik.md#exceptions),
[POL-0045](../07.observability/0045-prometheus.md#exceptions))이 소유한다.

#### Maintenance window residuals

2026-10-15 owner는 아래 잔여 위험을 **2026-11-15까지** 받아들였다(마지막 행은 2026-10-21 추가). 2026-10-27 owner는 sealed 정리·남겨 둔 W2 custody·만료 없는 renderer token 세 행을 같은 범위·보완 통제·종료 조건으로 **2026-12-15까지** 다시 받아들였다. token·root·lock은 바꾸지 않았다. 같은 날 owner는 UID 100 공유와 암호화 안 된 swap 두 행도 같은 범위·종료 조건으로 **2026-12-15까지** 다시 받아들였다. 2026-11-29 owner는 다섯 행 모두를 같은 범위·보완 통제·종료 조건으로 **2027-01-15까지** 다시 받아들였다. 2026-12-22 owner는 다섯 행을 다시 결정했다. UID 100 공유, sealed 정리, 남겨 둔 W2 custody, renderer token 네 행은 같은 보완 통제·종료 조건으로 **2027-03-31까지** 받아들이고 그날까지 다시 결정한다. renderer token은 renderer ACL의 7개 KV 경로 전체로 범위를 정해 받아들였으며, 경로를 더하려면 새 결정이 필요하다. swap 행은 R123을 처음 적용하는 다음 window까지, 늦어도 2027-03-31까지만 받아들이고, 그 window의 Task 기록으로 닫는다. UID 100과
swap은 기록 전부터 있던 조건이며, window 전에 기록해 window의 편차로 다룬다.

| 잔여 위험 | 범위와 위험 | 종료 조건 |
| --- | --- | --- |
| UID 100 공유 | host `dhcpcd` 계정이 OpenBao와 같은 UID라 audit log, TLS server key, Raft data, Agent token·SecretID·`role_id`, 렌더 값, exec 중 container 안 `bao` 환경의 token을 읽을 수 있다. dhcpcd 권한 분리 process는 chroot된다 | OpenBao를 host에 없는 UID로 옮기거나 경로 권한으로 막음 |
| 암호화 안 된 swap | host `/swap.img`가 암호화되지 않아 tmpfs의 custody·token page가 disk로 나갈 수 있고 `shred`가 그 사본을 지우지 못한다 | swap 암호화, 또는 window 동안 swap 끄기(R123). 이미 swap에 나간 과거 page는 swap을 꺼도 지워지지 않는다 |
| sealed 정리의 관리 접근 상실 | server가 sealed인 채 window가 멈추면 OIDC 확인 없이 root custody를 지운다. 복구는 share 2개로 unseal한 뒤 OIDC operator와 W1 절차 | 정리 전에 unseal할 수 있는 검토된 절차 |
| 남겨 둔 W2 custody | W2가 INDETERMINATE로 끝나면 snapshot 전용 token(최대 720시간)이 tmpfs에 남고, 다음 window의 W2·W3는 BLOCKED다 | 검토된 W2 복구 절차 |
| 만료 없는 renderer token | SecretID가 1회용이라 renderer AppRole은 24시간 periodic token을 준다(2026-10-21 owner 수용, 지금 HOME과 같은 방식). Agent가 갱신하는 한 만료가 없어, sink token을 복사한 쪽도 계속 갱신할 수 있다. 권한은 renderer ACL의 7개 소비자 KV 읽기다. 2026-12-22 owner가 이 7개 경로 전체를 범위로 받아들였다. sink는 0600이며, 갱신이 멈추면 24시간 안에 만료된다. W5 재발급은 이전 Agent token을 폐기하지 않는다 | W5에서 이전 Agent token을 폐기하는 검토된 절차, 또는 재인증 없이 유지되는 유한 수명 |

#### Approval and Review

매월, 그리고 이미지, persistence, 인증, 노출이 변경되기 전에 검토한다.

## Enforcement

### Mechanisms

Compose/profile 검증과 [runbook](../../03.runbooks/04.security-and-secrets/0085-openbao.md)이 별도의 정적/런타임 증거를
제공한다. 예상치 못한 서비스, 마운트, 인증, readiness 상태가 보이면 중단한다.

### Limits

이 정책은 아래 규칙에 대해 명명된 자동 검사를 연결하지 않거나 수동 검토에 맡긴다.

- 기본 보호: 명명된 검사 없음 R1~R5 (`POL-0085-` 접두)
- 사람 관리: 명명된 검사 없음 R6~R9 (`POL-0085-` 접두)
- Prometheus metrics: 명명된 검사 없음 R10~R17, R19; 수동 검토 R18 (`POL-0085-` 접두)
- k8s auth: 명명된 검사 없음 R20~R25, R27~R32; 수동 검토 R26 (`POL-0085-` 접두)
- root 토큰: 명명된 검사 없음 R33~R37, R39~R42; 수동 검토 R38 (`POL-0085-` 접두)
- 영속/제거: 명명된 검사 없음 R43~R51, R53; 수동 검토 R52 (`POL-0085-` 접두)
- window 자격 증명: 명명된 검사 없음 R54~R67 (`POL-0085-` 접두)
- P01 통제: 명명된 검사 없음 R68~R85 (`POL-0085-` 접두)
- issuance 통제: 명명된 검사 없음 R86~R92 (`POL-0085-` 접두)
- P02 catalog: 명명된 검사 없음 R93~R99, R101~R111; 수동 검토 R100 (`POL-0085-` 접두)
- topology·secret 층·seal: 명명된 검사 없음 R112~R115; 수동 검토 R116 (`POL-0085-` 접두)
- native TLS: 명명된 검사 있음 R117~R120, R122; 명명된 검사 없음 R121 (`POL-0085-` 접두). R117의 probe는 window에서만 돈다.
- maintenance window의 host swap: 명명된 검사 없음 R123 (`POL-0085-` 접두). Runbook W0의 `swapon --show` 확인은 사람이 한다.
- 개별 규칙마다 명명된 전용 검사는 거의 없다. 정책이 명명한 메커니즘은 Compose/profile 검증과 Runbook이며 별도의 정적/런타임 증거를 제공할 뿐 위 규칙 중 어느 것을 검증하는지 본문이 연결하지 않는다.
- 정적 설정은 실제 backup이나 recovery의 증거가 아니다.

## Ownership

### Owner

정책 소유자는 @buenhyden이다.

### Review Triggers

- [Guide](../../01.guides/04.security-and-secrets/0085-openbao.md), [Runbook](../../03.runbooks/04.security-and-secrets/0085-openbao.md)

- [Operations index](../../README.md)
- [Upstream documentation](https://openbao.org/docs/agent-and-proxy/agent/)
- [OpenBao unauthenticated generate-root deprecation](https://openbao.org/community/deprecation/unauthed-generate-root/)
