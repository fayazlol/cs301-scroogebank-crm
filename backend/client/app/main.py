from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import boto3
from datetime import datetime

app = Flask(__name__)
CORS(app)

# DynamoDB setup
dynamodb = boto3.resource(
    'dynamodb', region_name=os.getenv('AWS_REGION', 'ap-southeast-1'))
clients_table = dynamodb.Table(
    os.getenv('CLIENTS_TABLE', 'scrooge-crm-dev-clients'))


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'}), 200


@app.route('/clients', methods=['GET'])
def get_clients():
    agent_id = request.args.get('agentId')

    try:
        if agent_id:
            response = clients_table.query(
                IndexName='AgentIdIndex',
                KeyConditionExpression='agentId = :agentId',
                ExpressionAttributeValues={':agentId': agent_id}
            )
        else:
            response = clients_table.scan()

        return jsonify(response['Items']), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/clients/<client_id>', methods=['GET'])
def get_client(client_id):
    try:
        response = clients_table.get_item(Key={'id': client_id})
        if 'Item' not in response:
            return jsonify({'error': 'Client not found'}), 404
        return jsonify(response['Item']), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/clients', methods=['POST'])
def create_client():
    try:
        data = request.json

        # Generate client ID
        client_id = f"C{str(datetime.now().timestamp()).replace('.', '')}"

        client_data = {
            'id': client_id,
            **data,
            'verificationStatus': 'Pending',
            'accountCount': 0,
            'createdAt': datetime.utcnow().isoformat()
        }

        clients_table.put_item(Item=client_data)
        return jsonify(client_data), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/clients/<client_id>', methods=['DELETE'])
def delete_client(client_id):
    try:
        clients_table.delete_item(Key={'id': client_id})
        return jsonify({'success': True}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=os.getenv(
        'FLASK_DEBUG', 'False') == 'True')
