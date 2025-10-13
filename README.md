# cs301_scroogebank

Every commit message should look like this:

`<type>: [<Jira-Ticket>] <Summary>`

-   **type**: What kind of change is this? (`feat`, `fix`, `chore`, etc.)
-   **Jira-Ticket**: The ticket number from our Jira board.
-   **Summary**: A quick, lowercase summary of what you did.

---

## Commit Types

-   `feat`: Adding a new feature.
-   `fix`: Squashing a bug.
-   `chore`: Updating dependencies, build scripts, or other non-user-facing stuff.
-   `docs`: Writing or fixing documentation.
-   `style`: Formatting changes, fixing typos, adding semicolons—nothing that changes the logic.
-   `refactor`: Reworking code without adding features or fixing bugs.
-   `test`: Adding or improving tests.

---
# Deployment of backend code to ECR

---

## 1. Prerequisites

Before you begin, ensure you have installed and configured on your local machine:

- **Terraform**: [Installation Guide](https://developer.hashicorp.com/terraform/tutorials/aws-get-started/install-cli)  

---

## 2. Infrastructure Setup with Terraform

This section covers how to use Terraform to create all the necessary AWS resources — from the network to the application servers.

---

### Step 2.1: Configure Your AWS Credentials

First, configure the AWS CLI with the credentials for your IAM user. This will create a credentials file that Terraform will automatically use. use the credentials from your learner lab for now

```bash
code ~/.aws/credentials 
```


### Step 2.2: Plan and Apply the Infrastructure

Now you can create the infrastructure.

#### Review the Plan
Preview all the resources that will be created:

```bash
terraform plan
```

#### Apply the Plan
If you’re satisfied with the plan, apply it:

```bash
terraform apply -auto-approve
```

> This process can take **15–20 minutes**, as services like **RDS** and **ElastiCache** take time to provision.

Head to ec2 Load Balancer, and retrieve the dns url of the alb

---

## 3. Backend Application Deployment

Once the infrastructure is up, your backend team can deploy their microservices (e.g., **Client** and **Account**).

This involves building a Docker image and pushing it to the **ECR** repository that Terraform created.

---

### Step 3.1: Build Your Docker Image

Navigate to the source code directory for your microservice (e.g., the `client-service` folder) — it should contain a `Dockerfile`.

```bash
# Example for the 'client' service
docker build -t client-app .
```

> **Troubleshooting:**  
> If you see an error like:
> ```
> The system cannot find the file specified
> Cannot connect to the Docker daemon
> ```
> It means **Docker Desktop is not running**. Start Docker Desktop and wait until it’s ready before rerunning the command.

---

### Step 3.2: Authenticate Docker with ECR

You need to grant Docker permission to push to your private AWS registry. Run this command to get a temporary login token:

```bash
aws ecr get-login-password --region <region> | docker login --username AWS --password-stdin <your-aws-account-id>.dkr.ecr.<region>.amazonaws.com
```

You should see:

```
Login Succeeded
```

---

### Step 3.3: Tag and Push the Image

Before pushing, tag your image with the full ECR repository name.

#### Tag the Image

```bash
# Format
docker tag <local-image-name>:latest <your-aws-account-id>.dkr.ecr.<region>.amazonaws.com/scrooge-crm-app-dev/client-app:latest 
```

#### Push the Image

```bash
docker push <your-aws-account-id>.dkr.ecr.<region>.amazonaws.com/scrooge-crm-app-dev/client-app:latest 
```

Once the push completes, the **ECS service** will automatically detect the new image (if tagged as `:latest`) and start a new task with your updated code.

---

## 4. Testing Your Deployed Service

The **Application Load Balancer (ALB)** routes traffic based on the path.  
To test your service, combine the ALB’s DNS name with your service’s path pattern.

- **ALB DNS Name:** Get this from the `terraform apply` output.  
- **Service Path:** Defined in your `variables.tf` file (e.g., `/client/*` or `/account/*`).

Use a tool like **Postman** or **curl** to test your endpoints.

---

### Example using `curl`

```bash
# Example:
# ALB DNS: my-alb-12345.us-east-1.elb.amazonaws.com
# Endpoint: /client/all

curl http://my-alb-12345.us-east-1.elb.amazonaws.com/client/all
```

The ALB will route this request to your **client-app** container, and you should receive a response from your application.

