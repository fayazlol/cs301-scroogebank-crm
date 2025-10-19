#!/bin/bash

# you will need to scp the mock_transactions.py and sftp.service first before executing this
sudo dnf update -y
sudo dnf install -y openssh openssh-server python3
mkdir -p sftp/transactions
sudo mv sftp.service /etc/systemd/system
sudo systemctl daemon-reload
sudo systemctl enable sftp.service
sudo systemctl start sftp.service
