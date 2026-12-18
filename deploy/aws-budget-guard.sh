#!/bin/bash
# Credit guard: when gross usage (before credits) since START passes GUARD_USD, AWS Budgets
# stops the staging EC2 and RDS instances by itself and e-mails BUDGET_EMAILS.
# Nothing is deleted; start them again by hand if credits are left. Run after aws-provision.sh.
#   AWS_PROFILE=jester BUDGET_EMAILS="a@x.com,b@y.com" deploy/aws-budget-guard.sh
# Note: AWS restarts a stopped RDS instance after 7 days; check it after the guard fires.
set -euo pipefail

export AWS_REGION="${AWS_REGION:-eu-north-1}"
NAME=jester-staging
GUARD="$NAME-credit-guard"
GUARD_USD="${GUARD_USD:-90}"
START="${START:-2026-12-01}"
BUDGET_EMAILS="${BUDGET_EMAILS:?comma-separated e-mails}"

ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
INSTANCE=$(aws ec2 describe-instances --filters "Name=tag:Name,Values=$NAME" "Name=instance-state-name,Values=pending,running,stopped" \
  --query 'Reservations[0].Instances[0].InstanceId' --output text)
[ "$INSTANCE" != "None" ] || { echo "no $NAME EC2 instance"; exit 1; }
SUBS=$(python -c "import sys,json;print(json.dumps([{'SubscriptionType':'EMAIL','Address':a.strip()} for a in sys.argv[1].split(',')]))" "$BUDGET_EMAILS")

# Cumulative budget (yearly period from START, no reset at New Year), gross cost before credits
aws budgets create-budget --account-id "$ACCOUNT" \
  --budget "{\"BudgetName\":\"$GUARD\",\"BudgetLimit\":{\"Amount\":\"100\",\"Unit\":\"USD\"},\"TimeUnit\":\"ANNUALLY\",\"TimePeriod\":{\"Start\":\"$START\"},\"BudgetType\":\"COST\",\"CostTypes\":{\"IncludeCredit\":false,\"IncludeRefund\":false}}" \
  2>/dev/null || echo "budget $GUARD exists"

# Role that Budgets uses to run the stop documents (AWS managed policy)
aws iam create-role --role-name "$GUARD" --assume-role-policy-document \
  '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"budgets.amazonaws.com"},"Action":"sts:AssumeRole"}]}' \
  >/dev/null 2>&1 || echo "role exists"
aws iam attach-role-policy --role-name "$GUARD" \
  --policy-arn arn:aws:iam::aws:policy/AWSBudgetsActions_RolePolicyForResourceAdministrationWithSSM
ROLE_ARN="arn:aws:iam::$ACCOUNT:role/$GUARD"
sleep 10  # role propagation

EXISTING=$(aws budgets describe-budget-actions-for-budget --account-id "$ACCOUNT" --budget-name "$GUARD" \
  --query 'Actions[].Definition.SsmActionDefinition.ActionSubType' --output text)
add_action() {  # $1 subtype, $2 instance id
  case " $EXISTING " in *" $1 "*) echo "action $1 exists"; return;; esac
  aws budgets create-budget-action --account-id "$ACCOUNT" --budget-name "$GUARD" \
    --notification-type ACTUAL --action-type RUN_SSM_DOCUMENTS \
    --action-threshold "ActionThresholdValue=$GUARD_USD,ActionThresholdType=ABSOLUTE_VALUE" \
    --definition "{\"SsmActionDefinition\":{\"ActionSubType\":\"$1\",\"Region\":\"$AWS_REGION\",\"InstanceIds\":[\"$2\"]}}" \
    --execution-role-arn "$ROLE_ARN" --approval-model AUTOMATIC --subscribers "$SUBS" \
    --query ActionId --output text
}
add_action STOP_EC2_INSTANCES "$INSTANCE"
add_action STOP_RDS_INSTANCES "$NAME"

aws budgets describe-budget-actions-for-budget --account-id "$ACCOUNT" --budget-name "$GUARD" \
  --query 'Actions[].[Definition.SsmActionDefinition.ActionSubType,ActionThreshold.ActionThresholdValue,ApprovalModel,Status]' --output table
