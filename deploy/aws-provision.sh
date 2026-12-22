#!/bin/bash
# One-time creation of the staging resources in eu-north-1 (SDD 1.3, first increment parts only).
# Run once with the IAM deploy user's credentials (aws configure --profile jester).
#   AWS_PROFILE=jester SSH_CIDRS="1.2.3.4/32,5.6.7.8/32" BUDGET_EMAILS="a@x.com,b@y.com" deploy/aws-provision.sh
# Prints the values for ~/jester/.env on the server. Secrets are written to ~/.jester-staging/, never the repo.
#
# Free plan: everything below is paid from the USD 100 credits (about USD 35/month in eu-north-1:
# EC2 t3.small ~16, RDS db.t4g.micro + 20 GB ~15, public IPv4 ~4). A Free plan account is never
# charged; when credits run out AWS stops the resources until the plan is upgraded.
set -euo pipefail

export AWS_REGION="${AWS_REGION:-eu-north-1}"
NAME=jester-staging
BUCKET="${BUCKET:-jester-recordings-staging}"
SSH_CIDRS="${SSH_CIDRS:?comma-separated team IPs for SSH, e.g. 1.2.3.4/32}"
BUDGET_EMAILS="${BUDGET_EMAILS:?comma-separated e-mails for the budget alerts}"
BUDGET_USD="${BUDGET_USD:-35}"
SECRETS="$HOME/.jester-staging"
mkdir -p "$SECRETS" && chmod 700 "$SECRETS"
cd "$(dirname "$0")"  # user-data is read as file://bootstrap-ec2.sh

ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
VPC=$(aws ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text)
echo "account $ACCOUNT, default VPC $VPC, region $AWS_REGION"

# --- Budget: gross monthly usage before credits, so the alerts show how fast credits go ---
SUBS=$(python -c "import sys,json;print(json.dumps([{'SubscriptionType':'EMAIL','Address':a.strip()} for a in sys.argv[1].split(',')]))" "$BUDGET_EMAILS")
NOTE() { echo "{\"Notification\":{\"NotificationType\":\"$1\",\"ComparisonOperator\":\"GREATER_THAN\",\"Threshold\":$2,\"ThresholdType\":\"PERCENTAGE\"},\"Subscribers\":$SUBS}"; }
aws budgets create-budget --account-id "$ACCOUNT" \
  --budget "{\"BudgetName\":\"$NAME\",\"BudgetLimit\":{\"Amount\":\"$BUDGET_USD\",\"Unit\":\"USD\"},\"TimeUnit\":\"MONTHLY\",\"BudgetType\":\"COST\",\"CostTypes\":{\"IncludeCredit\":false,\"IncludeRefund\":false}}" \
  --notifications-with-subscribers "[$(NOTE ACTUAL 50),$(NOTE ACTUAL 80),$(NOTE FORECASTED 100)]" \
  || echo "budget exists, skipped"

# --- S3 bucket: private, encrypted ---
aws s3api create-bucket --bucket "$BUCKET" \
  --create-bucket-configuration LocationConstraint="$AWS_REGION" >/dev/null 2>&1 \
  || aws s3api head-bucket --bucket "$BUCKET" \
  || { echo "bucket name $BUCKET is taken by another account; set BUCKET=..."; exit 1; }
aws s3api put-public-access-block --bucket "$BUCKET" --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-encryption --bucket "$BUCKET" --server-side-encryption-configuration \
  '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'

# --- IAM role for EC2: this bucket only ---
aws iam create-role --role-name "$NAME-ec2" --assume-role-policy-document \
  '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}' \
  >/dev/null || echo "role exists"
aws iam put-role-policy --role-name "$NAME-ec2" --policy-name "$NAME-s3" --policy-document "{
  \"Version\":\"2012-10-17\",\"Statement\":[
    {\"Effect\":\"Allow\",\"Action\":[\"s3:ListBucket\"],\"Resource\":\"arn:aws:s3:::$BUCKET\"},
    {\"Effect\":\"Allow\",\"Action\":[\"s3:GetObject\",\"s3:PutObject\",\"s3:DeleteObject\"],\"Resource\":\"arn:aws:s3:::$BUCKET/*\"}]}"
aws iam create-instance-profile --instance-profile-name "$NAME-ec2" >/dev/null || echo "profile exists"
aws iam add-role-to-instance-profile --instance-profile-name "$NAME-ec2" --role-name "$NAME-ec2" \
  2>/dev/null || true

# --- Security groups: web 80/443 open, SSH team only; DB only from the web SG ---
SG_WEB=$(aws ec2 create-security-group --group-name "$NAME-web" --description "Jester staging web" \
  --vpc-id "$VPC" --query GroupId --output text 2>/dev/null \
  || aws ec2 describe-security-groups --filters Name=group-name,Values="$NAME-web" --query 'SecurityGroups[0].GroupId' --output text)
for port in 80 443; do
  aws ec2 authorize-security-group-ingress --group-id "$SG_WEB" --protocol tcp --port $port --cidr 0.0.0.0/0 2>/dev/null || true
done
IFS=, read -ra CIDRS <<< "$SSH_CIDRS"
for cidr in "${CIDRS[@]}"; do
  aws ec2 authorize-security-group-ingress --group-id "$SG_WEB" --protocol tcp --port 22 --cidr "$cidr" 2>/dev/null || true
done
SG_DB=$(aws ec2 create-security-group --group-name "$NAME-db" --description "Jester staging RDS" \
  --vpc-id "$VPC" --query GroupId --output text 2>/dev/null \
  || aws ec2 describe-security-groups --filters Name=group-name,Values="$NAME-db" --query 'SecurityGroups[0].GroupId' --output text)
aws ec2 authorize-security-group-ingress --group-id "$SG_DB" --protocol tcp --port 5432 --source-group "$SG_WEB" 2>/dev/null || true

# --- SSH key pair (private key stays local) ---
if [ ! -f "$SECRETS/$NAME.pem" ]; then
  aws ec2 create-key-pair --key-name "$NAME" --query KeyMaterial --output text > "$SECRETS/$NAME.pem"
  chmod 600 "$SECRETS/$NAME.pem"
fi

# --- EC2 t3.small, Ubuntu 24.04, 20 GB gp3, instance role, Docker via user-data ---
AMI=$(aws ssm get-parameter --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id --query Parameter.Value --output text)
sleep 10  # instance profile propagation
INSTANCE=$(aws ec2 run-instances --image-id "$AMI" --instance-type t3.small --key-name "$NAME" \
  --security-group-ids "$SG_WEB" --iam-instance-profile Name="$NAME-ec2" \
  --block-device-mappings '[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":20,"VolumeType":"gp3"}}]' \
  --metadata-options HttpTokens=required \
  --user-data file://bootstrap-ec2.sh \
  --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$NAME}]" \
  --query 'Instances[0].InstanceId' --output text)
aws ec2 wait instance-running --instance-ids "$INSTANCE"
ALLOC=$(aws ec2 allocate-address --domain vpc --query AllocationId --output text)
aws ec2 associate-address --instance-id "$INSTANCE" --allocation-id "$ALLOC" >/dev/null
IP=$(aws ec2 describe-addresses --allocation-ids "$ALLOC" --query 'Addresses[0].PublicIp' --output text)

# --- RDS PostgreSQL (newest 18.x if offered), smallest Free plan class, private ---
PG=$(aws rds describe-db-engine-versions --engine postgres --query "DBEngineVersions[?starts_with(EngineVersion,'18')].EngineVersion | [-1]" --output text)
[ "$PG" = "None" ] && PG=$(aws rds describe-db-engine-versions --engine postgres --default-only --query 'DBEngineVersions[0].EngineVersion' --output text)
DB_PASS=$(openssl rand -hex 20)
echo "$DB_PASS" > "$SECRETS/db-password" && chmod 600 "$SECRETS/db-password"
aws rds create-db-instance --db-instance-identifier "$NAME" --engine postgres --engine-version "$PG" \
  --db-instance-class db.t4g.micro --allocated-storage 20 --storage-type gp2 \
  --master-username jester --master-user-password "$DB_PASS" --db-name jester \
  --vpc-security-group-ids "$SG_DB" --no-publicly-accessible --backup-retention-period 1 \
  --no-multi-az --storage-encrypted >/dev/null
echo "waiting for RDS (5-10 min)..."
aws rds wait db-instance-available --db-instance-identifier "$NAME"
DB_HOST=$(aws rds describe-db-instances --db-instance-identifier "$NAME" --query 'DBInstances[0].Endpoint.Address' --output text)

DASHED=${IP//./-}
cat <<EOF

Staging resources are ready. PostgreSQL $PG, instance $INSTANCE, Elastic IP $IP.
SSH key: $SECRETS/$NAME.pem   DB password: $SECRETS/db-password

Values for ~/jester/.env on the server (see deploy/.env.staging.example):
APP_HOST=jester.$DASHED.sslip.io
TS_HOST=ts.$DASHED.sslip.io
DATABASE_URL=postgresql+psycopg://jester:<db-password>@$DB_HOST:5432/jester?sslmode=require
CORS_ORIGINS=["https://jester.$DASHED.sslip.io"]
TEST_SERVER_URL=https://ts.$DASHED.sslip.io
EOF
