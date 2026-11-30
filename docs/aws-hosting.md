# AWS hosting plan

This is the recommended first production shape for Startup OS. It keeps the
Discord connection alive, retains ingested data, and does not publicly expose
the database or source credentials.

```mermaid
flowchart LR
  D[Discord / Drive / Zoom / OpenAI] <--> B[ECS Fargate: bot]
  B -->|private HTTP| A[ECS Fargate: Company Brain API]
  A --> R[(RDS PostgreSQL)]
  B --> S[AWS Secrets Manager]
  A --> S
  Q[QM adapter, later] -->|authenticated HTTPS or private network| A
```

## AWS services

| Service | Purpose | Exposure |
|---|---|---|
| ECR | Stores the bot and API images | Private |
| ECS on Fargate | Runs one long-lived Discord bot task and the API service | Private subnets |
| RDS for PostgreSQL | Stores Company Brain data and source cursors | Private subnets; no public access |
| Secrets Manager | Holds source credentials and the Company Brain API key | IAM-role access only |
| CloudWatch Logs | Retains bot/API logs and supports alarms | AWS account only |
| Application Load Balancer | Optional HTTPS entry point for an external QM integration | Add only when QM needs it |

The bot needs one continuously running task: Discord uses a persistent gateway
connection and the Drive/Zoom polls run in that process. The API can be a
separate ECS service. Keep bot-to-API traffic private using ECS Service Connect
or service discovery; an internet-facing load balancer is not needed until an
external QM client is ready.

## Do not create a new long-lived IAM user

For a human administrator, enable MFA on the AWS root user, keep root for
account-recovery-only tasks, and create an administrator identity in **AWS IAM
Identity Center** for normal console and CLI work. Use a deployment role with
temporary credentials for infrastructure changes. AWS recommends roles and
temporary credentials over IAM users with long-lived access keys.

The running workloads need distinct roles:

- **ECS task execution role:** pull from ECR, publish logs, and retrieve the
  task's secret values.
- **Bot task role:** read only the bot's required secrets.
- **API task role:** read only the Company Brain database and API-key secrets.

Start broad only during initial setup, then use IAM Access Analyzer and logs to
reduce each role to least privilege. Do not put AWS, Zoom, Google, Discord, or
OpenAI keys in Git, image layers, task definitions, or plaintext ECS variables.

## Secrets to create

Use one secret per environment (`startup-os/prod/...`), and grant each task only
the secret ARNs it needs.

- Bot: Discord token, OpenAI key, Zoom account/client/secret, Company Brain API
  key, email credentials, and Google Drive credentials.
- API: PostgreSQL connection data and Company Brain API key.

For Google Drive, prefer a service account whose access is limited to the pilot
folder, or add durable OAuth-token storage before using desktop OAuth in ECS.
The current desktop-OAuth flow writes its refreshed token to a local file;
Fargate task storage is ephemeral, so that file cannot be the production source
of truth.

## Required implementation work before production

1. **Containerize `bot.py`.** The repository only has a Dockerfile for the
   Company Brain API today. Build and publish a separate bot image, then run it
   as an ECS service with desired count 1.
2. **Move SQLite cursor/state to PostgreSQL.** `brain.db` is ephemeral in
   Fargate. The migration already creates `company_brain.source_cursors`, but
   the bot does not use it yet. Store source cursors there before deployment so
   a task restart does not re-backfill every source. Company Brain's idempotency
   keys protect stored API items, but they do not replace reliable poll cursors.
3. **Add infrastructure as code.** Use Terraform, CDK, or CloudFormation to
   create the VPC, private subnets, RDS, ECR, ECS services, IAM roles, secrets,
   logging, and alarms. Do not reproduce this by hand for each environment.
4. **Define the QM boundary.** The API already exposes authenticated
   `GET /v1/items?scope=...`, but a QM client/tool is not implemented. Keep the
   endpoint private until that adapter and its scope-to-user authorization are
   reviewed.

## Provisioning order

1. Select an AWS account and region; enable billing alerts.
2. Secure root access with MFA and create the human IAM Identity Center admin.
3. Create networking, Secrets Manager entries, ECR repositories, and least-
   privilege ECS roles.
4. Provision private RDS PostgreSQL, then deploy the Company Brain API and
   validate `/health` from inside the VPC.
5. Deploy the bot with `COMPANY_BRAIN_URL` pointing at the private API and run
   a synthetic source ingest.
6. Confirm a restart preserves source cursors, verify no secret appears in logs,
   and configure CloudWatch alarms for task failures and API errors.

## References

- [AWS IAM security best practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [AWS root-user best practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/root-user-best-practices.html)
- [ECS services and private service connectivity](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ecs_services.html)
- [Passing Secrets Manager values to ECS tasks](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definition_parameters.html)
