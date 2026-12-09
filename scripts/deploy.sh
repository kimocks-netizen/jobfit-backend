#!/usr/bin/env bash
# deploy.sh — build and deploy jobfit-backend to AWS (account 586631276959 — vula-pay)
# Usage:
#   ./scripts/deploy.sh          # deploy to dev (default)
#   ./scripts/deploy.sh prod     # deploy to prod

set -euo pipefail

# ── Config ────────────────────────────────────────────────────────────────────
PROFILE="vula-pay"
REGION="af-south-1"
STACK="jobfit-backend"
ENV="${1:-dev}"
EXPECTED_ACCOUNT="586631276959"

# ── Colours ───────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'
info()    { echo -e "${CYAN}▶ $*${NC}"; }
success() { echo -e "${GREEN}✓ $*${NC}"; }
warn()    { echo -e "${YELLOW}⚠ $*${NC}"; }
error()   { echo -e "${RED}✗ $*${NC}"; exit 1; }

# ── Guard: correct AWS account ────────────────────────────────────────────────
info "Verifying AWS account..."
ACCOUNT=$(aws sts get-caller-identity --profile "$PROFILE" --query Account --output text 2>&1) \
  || error "Could not authenticate with profile '$PROFILE'. Run: aws configure --profile $PROFILE"

if [ "$ACCOUNT" != "$EXPECTED_ACCOUNT" ]; then
  error "Wrong account! Got $ACCOUNT, expected $EXPECTED_ACCOUNT (vula-pay). Check your '$PROFILE' profile."
fi
success "Account $ACCOUNT confirmed (profile: $PROFILE)"

# ── Guard: confirm prod deploy ────────────────────────────────────────────────
if [ "$ENV" = "prod" ]; then
  warn "You are deploying to PRODUCTION."
  read -r -p "  Type 'yes' to continue: " CONFIRM
  [ "$CONFIRM" = "yes" ] || error "Aborted."
fi

# ── Load .env ─────────────────────────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/../.env"

if [ ! -f "$ENV_FILE" ]; then
  error ".env file not found at $ENV_FILE"
fi

info "Loading .env..."
set -a; source "$ENV_FILE"; set +a

# ── Push SSM parameters ───────────────────────────────────────────────────────
info "Syncing SSM parameters to /jobfit/..."

ssm_put() {
  local NAME="$1" VALUE="$2" TYPE="${3:-SecureString}"
  if [ -z "$VALUE" ]; then warn "Skipping $NAME — not set in .env"; return; fi
  aws ssm put-parameter \
    --profile "$PROFILE" --region "$REGION" \
    --name "/jobfit/$NAME" \
    --value "$VALUE" \
    --type "$TYPE" --overwrite --output text > /dev/null
  success "SSM /jobfit/$NAME"
}

# AWS
ssm_put "aws/access_key_id"        "${AWS_ACCESS_KEY_ID:-}"        "SecureString"
ssm_put "aws/secret_access_key"    "${AWS_SECRET_ACCESS_KEY:-}"    "SecureString"
ssm_put "aws/region_data"          "${AWS_REGION_DATA:-af-south-1}" "String"
ssm_put "aws/region_bedrock"       "${AWS_REGION_BEDROCK:-us-east-1}" "String"

# Supabase
ssm_put "supabase/url"             "${SUPABASE_URL:-}"             "String"
ssm_put "supabase/secret_key"      "${SUPABASE_SECRET_KEY:-}"      "SecureString"
ssm_put "supabase/jwt_secret"      "${SUPABASE_JWT_SECRET:-}"      "SecureString"

# Job Search APIs
ssm_put "apis/jsearch_key"         "${JSEARCH_API_KEY:-}"          "SecureString"
ssm_put "apis/adzuna_app_id"       "${ADZUNA_APP_ID:-}"            "SecureString"
ssm_put "apis/adzuna_app_key"      "${ADZUNA_APP_KEY:-}"           "SecureString"
ssm_put "apis/careerjet_affid"     "${CAREERJET_AFFID:-}"          "SecureString"

# App
ssm_put "app/jwt_secret"           "${JWT_SECRET:-}"               "SecureString"
ssm_put "app/environment"          "${ENV}"                        "String"

# S3
ssm_put "s3/cv_bucket"             "${CV_S3_BUCKET:-jobfit-cv-store}" "String"
ssm_put "s3/cv_bucket_region"      "${CV_S3_BUCKET_REGION:-us-east-1}" "String"

# Bedrock (only if set)
ssm_put "bedrock/agent_id"         "${BEDROCK_AGENT_ID:-}"         "String"
ssm_put "bedrock/agent_alias_id"   "${BEDROCK_AGENT_ALIAS_ID:-}"   "String"

# ── SAM build ─────────────────────────────────────────────────────────────────
info "Building SAM application..."
cd "$SCRIPT_DIR/.."
sam build --cached --parallel 2>&1 | tail -5

# ── SAM deploy ────────────────────────────────────────────────────────────────
info "Deploying stack '$STACK' to $REGION (env: $ENV)..."
sam deploy \
  --profile "$PROFILE" \
  --region "$REGION" \
  --stack-name "$STACK-$ENV" \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides "Environment=$ENV" \
  --no-fail-on-empty-changeset \
  2>&1

# ── Print the API URL ─────────────────────────────────────────────────────────
API_URL=$(aws cloudformation describe-stacks \
  --profile "$PROFILE" \
  --region "$REGION" \
  --stack-name "$STACK-$ENV" \
  --query "Stacks[0].Outputs[?OutputKey=='ApiEndpoint'].OutputValue" \
  --output text 2>/dev/null || echo "")

echo ""
success "Deploy complete! (env: $ENV)"
if [ -n "$API_URL" ]; then
  echo -e "  ${CYAN}API:${NC}    $API_URL"
  echo -e "  ${CYAN}Health:${NC} $(curl -s "$API_URL/health" 2>/dev/null || echo 'check manually')"
  echo ""
  warn "Update jobfit-web/.env → VITE_API_URL=$API_URL"
fi

# bash scripts/deploy.sh        # dev
# bash scripts/deploy.sh prod   # prod
