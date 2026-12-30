# ECS CI/CD Pipeline Demo

A containerised Flask app deployed to AWS ECS Fargate by GitHub Actions, with CloudWatch logs and email alarms.

> The AWS resources were deleted after testing to avoid charges. To run the pipeline again, recreate them using the steps below.

## Architecture

    Push to main -> GitHub Actions (OIDC login) -> Docker build -> Amazon ECR
                                                                      |
                                                                 ECS Fargate
                                                                      |
              SNS email <- CloudWatch alarm <- metric filter <- CloudWatch Logs

**Tools:** Python, Flask, Gunicorn, Docker, Git, GitHub Actions, IAM, EC2, ECR, ECS Fargate, CloudWatch, SNS
**Region:** `ap-south-1` (Mumbai)

## Project files

| File | Purpose |
|---|---|
| `app.py` | Flask app with `/` and `/health` |
| `requirements.txt` | Python dependencies |
| `Dockerfile` | Builds the image and runs it as a non-root user |
| `.dockerignore`, `.gitignore` | Keep local files out of the image and repo |
| `.github/workflows/deploy.yml` | CI/CD pipeline |

## Steps

### 1. Run locally (Windows PowerShell)

    python -m venv .venv
    Set-ExecutionPolicy -Scope Process RemoteSigned
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    flask --app app run --port 8000

Check `http://localhost:8000/health`.

### 2. Push to GitHub

    git init
    git add .
    git commit -m "Add Flask app"
    git branch -M main
    git remote add origin https://github.com/0manthan/ecs-pipeline-demo.git
    git pull --rebase origin main
    git push -u origin main

### 3. Build and test on EC2

Launch Amazon Linux 2023 (`t3.micro`), allow ports 22 and 8000 from your IP, and connect.

    sudo dnf install -y git docker
    sudo systemctl enable --now docker
    git clone https://github.com/0manthan/ecs-pipeline-demo.git
    cd ecs-pipeline-demo
    sudo docker build -t ecs-demo .
    sudo docker run -d --restart unless-stopped -p 8000:8000 ecs-demo
    curl http://localhost:8000/health

### 4. Push the image to ECR

Create a private repository `ecs-demo`. Attach a role with `AmazonEC2ContainerRegistryPowerUser` to the instance, then:

    REGISTRY=<ACCOUNT_ID>.dkr.ecr.ap-south-1.amazonaws.com
    aws ecr get-login-password --region ap-south-1 | sudo docker login --username AWS --password-stdin $REGISTRY
    sudo docker tag ecs-demo:latest $REGISTRY/ecs-demo:v1
    sudo docker push $REGISTRY/ecs-demo:v1

### 5. Deploy on ECS Fargate

1. Create cluster `ecs-demo-cluster`.
2. Create task definition `ecs-demo-task` (0.25 vCPU, 0.5 GB, container `ecs-demo`, port 8000, CloudWatch logging).
3. Create security group `ecs-demo-sg` allowing port 8000 from your IP.
4. Create service `ecs-demo-service` with 1 task and public IP on.
5. Test `http://TASK_PUBLIC_IP:8000/health`, then terminate the EC2 instance.

### 6. Automate with GitHub Actions

1. In IAM, add the OIDC provider `https://token.actions.githubusercontent.com` with audience `sts.amazonaws.com`.
2. Create role `ecs-demo-github-role`, trusted only for this repo's `main` branch. The subject includes numeric IDs: `repo:OWNER@OWNER_ID/REPO@REPO_ID:ref:refs/heads/main`.
3. Allow it to push to the ECR repo, register and read task definitions, update the service, and pass `ecsTaskExecutionRole`.
4. Add `deploy.yml`. Each push to `main` builds an image tagged with the commit SHA, pushes it and deploys it.

### 7. Logs and alarms

1. Logs go to the log group `/ecs/ecs-demo-task`.
2. Create SNS topic `ecs-demo-alerts` and confirm the email subscription.
3. Alarm on `CPUUtilization` above 80% (`ecs-demo-high-cpu`).
4. Add a metric filter for 4xx and 5xx responses:

        [ip, id, user, time, request, status=4* || status=5*, size, referrer, agent]

5. Alarm on 1 or more errors per minute (`ecs-demo-http-errors`, a test threshold).
6. Test by visiting `/oops` until the alarm emails you.

## Problems we faced and how we solved them

| Problem | Cause | Solution |
|---|---|---|
| `python3` not working | Windows uses `python` here | Used `python` |
| `Activate.ps1` blocked | PowerShell execution policy | `Set-ExecutionPolicy -Scope Process RemoteSigned` |
| `git push` rejected | Remote had a commit missing locally | `git pull --rebase`, then push |
| Docker build failed on EC2 | `Dockerfile` was not in the repo | Created it from PowerShell, committed and pushed |
| `__pycache__` in the repo | It had been committed | `git rm -r --cached __pycache__` |
| No security group for ECS | It had not been created yet | Created `ecs-demo-sg` |
| `AssumeRoleWithWebIdentity` denied | Trust policy did not match | Regenerated it with the correct subject |
| `ecr:GetAuthorizationToken` denied | Role had no permissions | Added the inline policy |
| No alarm email | Only the CPU alarm existed; the first email was just the confirmation | Confirmed the subscription and added the error alarm |
| Could not find log groups | The console lists them under **Log Management** | Opened it from there |

## Screenshots

### GitHub Actions run
![Successful pipeline run](screenshots/actions.png)

### ECR repository
![ECR repository](screenshots/ecr.png)

### ECS service
![Running ECS task](screenshots/ecs.png)

### CloudWatch logs
![Log stream](screenshots/logs.png)

### Alarm and email
![Alarm in alarm state](screenshots/alarm.png)
![Alarm email](screenshots/email.png)

## Cleanup

Delete the ECS service and cluster, EC2 instance, ECR repository, alarms, log group, SNS topic, IAM roles and OIDC provider, and the project security groups.

## Future improvements

- Run tests in the pipeline
- Add a load balancer with HTTPS
- Define the infrastructure with Terraform
