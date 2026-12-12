# AWS hosting

## Phase 1: one always-on bot

Use one small Ubuntu EC2 instance in `us-east-2`. This is the shortest safe path
to keeping the Discord gateway connection alive without a laptop. It preserves
the existing SQLite cursor database and Google OAuth refresh token on its EBS
disk, so it is compatible with the bot as it exists today.

```
GitHub main ──► GitHub Actions ──► AWS Systems Manager ──► EC2 bot
                                                    │
Discord / Drive / Zoom / OpenAI ◄──────────────────┘
                  SQLite + OAuth token on encrypted EBS
```

Do **not** launch a public web server. The bot only needs outbound internet
access. Admin access and deployment both use AWS Systems Manager (SSM), so the
security group has no inbound rules and no SSH key pair is required.

### What to create in AWS

1. In **Ohio (`us-east-2`)**, launch an **Ubuntu 24.04 `t3.micro`** instance
   with a 20 GiB encrypted gp3 root volume. Leave it in the default VPC if this
   is the first deployment; attach an IAM role with
   `AmazonSSMManagedInstanceCore`.
2. Use a security group with **no inbound rules**. Keep the default outbound
   HTTPS access.
3. Do not set source credentials in EC2 user data, tags, GitHub Actions, or
   the repository. Put them only in `/etc/startup-os/bot.env` and
   `/var/lib/startup-os/` on the instance.
4. For a private repository, add a read-only GitHub deploy key to the repo and
   place its private half in `/opt/startup-os/.ssh/` before cloning. A public
   repository can use its HTTPS URL directly.

The root disk survives reboots. Before ever terminating the instance, make an
EBS snapshot if you want to retain the bot's SQLite history and Drive refresh
token.

### Bootstrap

After the instance reports **Managed** in Systems Manager, open a Session
Manager shell and run the bootstrap script. Replace the URL with the SSH URL
when using a private-repo deploy key:

```bash
sudo bash /tmp/ec2-bootstrap.sh https://github.com/DiegoFigarella/startup-os.git
```

The script lives in this repo at `scripts/ec2-bootstrap.sh`; transfer it with
SSM before the first clone. It creates the unprivileged `startup-os` user,
installs Python, creates the systemd service, and enables it. It deliberately
does **not** start the bot until its secrets are present.

Create the production environment file from
[`deploy/bot.env.example`](../deploy/bot.env.example), then restrict it:

```bash
sudo install --mode=600 --owner=root --group=startup-os /tmp/bot.env /etc/startup-os/bot.env
sudo install --mode=600 --owner=startup-os --group=startup-os /tmp/google-client.json /var/lib/startup-os/google-client.json
sudo install --mode=600 --owner=startup-os --group=startup-os /tmp/drive-token.json /var/lib/startup-os/drive-token.json
sudo systemctl start startup-os
sudo journalctl -u startup-os -f
```

The copied Drive token already has a refresh token, so the EC2 instance will
refresh access without a browser. The runtime database is
`/var/lib/startup-os/brain.db`.

### Deploy from GitHub

The workflow at [`.github/workflows/deploy-ec2.yml`](../.github/workflows/deploy-ec2.yml)
pulls `main` and restarts the service through SSM after every push. It needs an
AWS OIDC role trusted by this GitHub repository, with permission to send and
inspect an SSM Run Command for this one instance.

Set these **GitHub Actions variables** (not secrets) in the repository:

| Variable | Value |
|---|---|
| `AWS_REGION` | `us-east-2` |
| `AWS_EC2_INSTANCE_ID` | the bot instance ID |
| `AWS_DEPLOY_ROLE_ARN` | ARN of the GitHub OIDC deployment role |

The instance role needs only `AmazonSSMManagedInstanceCore`. The GitHub OIDC
role needs `ssm:SendCommand`, `ssm:GetCommandInvocation`, and the corresponding
SSM document/instance resources. Keep its trust policy limited to this
repository's `main` branch.

## Later: Company Brain

Do not provision RDS, ECS, an ALB, or a public Company Brain API for Phase 1.
They add cost and operational work without making Discord, Drive, Zoom, or
`/catchup` more reliable today. Move to private ECS/RDS only when QM needs the
shared PostgreSQL API or when the single bot needs high availability.
