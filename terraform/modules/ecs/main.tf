# -----------------------------------------------------------------------------
# ECR (Elastic Container Registry) REPOSITORY
# A private Docker image registry to store your application's container images.
# -----------------------------------------------------------------------------
resource "aws_ecr_repository" "main" {
  name = "${var.project_name}-app-${var.environment}"
}

# -----------------------------------------------------------------------------
# ECS TASK DEFINITION
# The blueprint for your application container. Defines the image, CPU, memory,
# roles, and port mappings.
# -----------------------------------------------------------------------------
resource "aws_ecs_task_definition" "main" {
  family                   = "${var.project_name}-task-${var.environment}"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.task_cpu
  memory                   = var.task_memory
  # task_role_arn            = aws_iam_role.ecs_task_role.arn  
  # execution_role_arn       = aws_iam_role.ecs_task_execution_role.arn
  execution_role_arn = data.aws_iam_role.lab_role.arn
  task_role_arn      = data.aws_iam_role.lab_role.arn 

  container_definitions = jsonencode([{
    name      = "${var.project_name}-container"
    image     = "${aws_ecr_repository.main.repository_url}:latest"
    essential = true
    portMappings = [{
      containerPort = var.container_port
      hostPort      = var.container_port
    }]

    # --- To add in the future ---
    # logging for cloudwatch
    # logConfiguration = {
    #   logDriver = "awslogs",
    #   options = {
    #     "awslogs-group"         = "/ecs/${var.project_name}-${var.environment}"
    #     "awslogs-region"        = var.aws_region
    #     "awslogs-stream-prefix" = "ecs"
    #   }
    # }
    #
    # 2. ENVIRONMENT VARIABLES: To pass database connection details.
    # environment = [
    #   { name = "DB_HOST", value = var.db_endpoint },
    #   { name = "DB_NAME", value = var.db_name },
    #   { name = "DB_USER", value = var.db_username }
    # ]
    #
    # 3. SECRETS: To securely inject the database password from AWS Secrets Manager.
    # secrets = [
    #   { name = "DB_PASSWORD", valueFrom = var.db_password_secret_arn }
    # ]
  }])
}

# -----------------------------------------------------------------------------
# ECS SERVICE
# Runs and maintains a specified number of instances of a task definition
# simultaneously in an ECS cluster.
# -----------------------------------------------------------------------------
resource "aws_ecs_service" "main" {
  name            = "${var.project_name}-service-${var.environment}"
  cluster         = var.ecs_cluster_name
  task_definition = aws_ecs_task_definition.main.arn
  launch_type     = "FARGATE"
  desired_count   = 2 

  network_configuration {
    subnets         = var.private_subnet_ids
    security_groups = [var.ecs_security_group_id]
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.main.arn
    container_name   = "${var.project_name}-container"
    container_port   = var.container_port
  }

  # --- TO ADD---
  # 1. AUTO SCALING: To handle changes in load automatically. You would add
  #    aws_appautoscaling_target and aws_appautoscaling_policy resources.
  #
  # 2. HEALTH CHECK GRACE PERIOD: To give your container time to start up
  #    before the load balancer marks it as unhealthy.
  # health_check_grace_period_seconds = 120
}

