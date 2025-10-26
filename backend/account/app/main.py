from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import boto3

app = Flask(__name__)
CORS(app)

dynamodb = boto3.resource(
    'dynamodb', region_name=os.getenv('AWS_REGION', 'ap-southeast-1'))
accounts_table = dynamodb.Table(
    os.getenv('ACCOUNTS_TABLE', 'scrooge-crm-dev-accounts'))


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'}), 200


@app.route('/accounts', methods=['GET'])
def get_accounts():
    client_id = request.args.get('clientId')

    try:
        if client_id:
            response = accounts_table.query(
                IndexName='ClientIdIndex',
                KeyConditionExpression='clientId = :clientId',
                ExpressionAttributeValues={':clientId': client_id}
            )
        else:
            response = accounts_table.scan()

        return jsonify(response['Items']), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/accounts/<account_id>', methods=['GET'])
def get_account(account_id):
    try:
        response = accounts_table.get_item(Key={'id': account_id})
        if 'Item' not in response:
            return jsonify({'error': 'Account not found'}), 404
        return jsonify(response['Item']), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002, debug=os.getenv(
        'FLASK_DEBUG', 'False') == 'True')
