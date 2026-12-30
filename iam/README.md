# IAM setup

Replace the `<...>` placeholders before use.

| Role | Trust policy | Permissions |
|---|---|---|
| `ecs-demo-github-role` | `github-trust-policy.json` | `github-deploy-policy.json` (inline) |
| `ecsTaskExecutionRole` | `task-execution-trust-policy.json` | AWS managed `AmazonECSTaskExecutionRolePolicy` |
| `ecs-demo-ec2-role` | `ec2-trust-policy.json` | AWS managed `AmazonEC2ContainerRegistryPowerUser` |

Also add the OIDC provider `https://token.actions.githubusercontent.com` with audience `sts.amazonaws.com`.
