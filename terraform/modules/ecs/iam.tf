#lab account cant create role zz

# resource "aws_iam_role" "ecs_task_execution_role" {
#   name = "${var.project_name}-ecs-execution-role-${var.environment}"
#   assume_role_policy = jsonencode({
#     Version = "2012-10-17"
#     Statement = [{
#       Action    = "sts:AssumeRole"
#       Effect    = "Allow"
#       Principal = { Service = "ecs-tasks.amazonaws.com" }
#     }]
#   })
# }

# resource "aws_iam_role_policy_attachment" "ecs_task_execution_role_policy" {
#   role       = aws_iam_role.ecs_task_execution_role.name
#   policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
# }

# # --- ECS Task Role ---
# # Grants the application container itself permissions to call other AWS services.
# resource "aws_iam_role" "ecs_task_role" {
#   name = "${var.project_name}-ecs-task-role-${var.environment}"
#   assume_role_policy = jsonencode({
#     Version = "2012-10-17"
#     Statement = [{
#       Action    = "sts:AssumeRole"
#       Effect    = "Allow"
#       Principal = { Service = "ecs-tasks.amazonaws.com" }
#     }]
#   })
# }


#use the labrole given which also has access to ecs task
data "aws_iam_role" "lab_role" {
  name = "LabRole"
}