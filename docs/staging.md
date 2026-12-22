# Staging (AWS Stockholm, eu-north-1)

SDD 1.3 minus the parts the first increment does not use: one EC2 host runs Caddy, api, web and
the test server with Docker Compose; PostgreSQL is RDS and files go to S3 through the instance role.

| Part | Choice |
|---|---|
| EC2 | Ubuntu 24.04, t3.small, 20 GB gp3, Elastic IP, 2 GB swap |
| RDS | PostgreSQL 18 (newest offered), db.t4g.micro, 20 GB, private, only from the EC2 security group |
| S3 | `jester-recordings-staging`, public access blocked, SSE, EC2 role limited to this bucket |
| HTTPS | Caddy + Let's Encrypt on sslip.io names: `jester.<ip>.sslip.io`, `ts.<ip>.sslip.io` |
| Cost | Free plan (USD 100 credits, never charged). About USD 35/month gross; budget alerts at 50%, 80% and forecast 100% of USD 35 (before credits) |

## 1. Account (once)
The account uses AWS's new sign-up (settings.aws.com, "project" structure). Selin owns it:
- There is no root user. Team members are invited by e-mail and get admin rights.
- IAM users work only for the CLI (no console login). Each admin creates an access key
  for themselves.
- The region is assigned from the billing address: Turkey gets **Stockholm (eu-north-1)**,
  not Frankfurt. SDD 1.3 says Frankfurt; it is corrected in SDD v2.

On the machine that runs the scripts: `aws configure --profile jester` with your access key,
region `eu-north-1`.

## 2. Create the resources (once)
```bash
AWS_PROFILE=jester SSH_CIDRS="<ip1>/32,<ip2>/32" BUDGET_EMAILS="<mail1>,<mail2>" bash deploy/aws-provision.sh
```
It prints the Elastic IP, the RDS endpoint and the values for `.env`. The SSH key and the DB
password stay in `~/.jester-staging/` on the machine that ran it; share them with the team
privately, never in the repo or chat.

## 2b. Credit guard (once)
```bash
AWS_PROFILE=jester BUDGET_EMAILS="<mail1>,<mail2>" bash deploy/aws-budget-guard.sh
```
A cumulative budget from 1 Dec (gross usage before credits). When it passes USD 90, AWS Budgets
stops the EC2 and RDS instances by itself (SSM stop documents, automatic approval) and e-mails
both addresses. Nothing is deleted. AWS restarts a stopped RDS after 7 days, so check it then.
The account only allows eu-north-1, so nothing can be started in another region by mistake.

On Windows Git Bash run the scripts with `MSYS_NO_PATHCONV=1`, otherwise `/aws/service/...`
parameter names are rewritten into Windows paths.

## 3. Server `.env` (once)
```bash
scp -i ~/.jester-staging/jester-staging.pem deploy/.env.staging.example ubuntu@<ip>:jester/.env
ssh -i ~/.jester-staging/jester-staging.pem ubuntu@<ip>   # then edit ~/jester/.env
```
`CREDENTIAL_KEY`: `python -c "import secrets,base64;print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"`.
S3 endpoint and keys stay empty: the instance role is used. `S3_REGION=eu-north-1` (the bucket's
region). `FAULT_ENDPOINT` stays empty; set it to one endpoint name only for the SDD-ST-ERR-01 test.

With `APP_ENV=staging` the api does not start without `CREDENTIAL_KEY`: a temporary key would make
the saved test passwords unreadable after a restart.

With `DEMO_MODE=true` there is no login: anyone can pick a demo account through the
`X-Demo-Account` header, so no real data may be entered on staging.

## 4. Deploy (at least daily from 18 Dec)
```bash
STAGING_HOST=<ip> STAGING_KEY=~/.jester-staging/jester-staging.pem make deploy          # origin/develop
STAGING_HOST=<ip> STAGING_KEY=... make deploy REF=v0.1.0-increment1                    # a tag
```
The script sends `git archive` of the ref over SSH (the server needs no GitHub access), keeps
`~/jester/.env`, rebuilds the containers; the api container runs the migrations itself when it starts.
Check: `https://jester.<ip>.sslip.io/health` and `cat ~/jester/REVISION` on the server.

## Saving credits
Stop EC2 and RDS when staging is not needed (RDS restarts itself after 7 days). Keep the
Elastic IP attached: a public IPv4 address is billed hourly either way.

## Moving to another provider later
Nothing here is AWS-specific in code: the database is `DATABASE_URL`, files are S3-compatible
through `S3_ENDPOINT_URL` + keys. On any VM, run the local `docker-compose.yml` (PostgreSQL +
MinIO) behind the same Caddyfile, restore with `pg_dump`/`pg_restore`, and copy the bucket with
`mc mirror`. Update SDD 1.3 if the provider changes.
