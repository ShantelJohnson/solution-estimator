import json
import boto3
import logging
from datetime import datetime

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3_client = boto3.client('s3')
bedrock_client = boto3.client('bedrock-runtime', region_name='us-east-1')
ssm_client = boto3.client('ssm')

BUCKET_NAME = 'bedrock-artifacts-926942775727'
PROCESSED_PREFIX = 'processed-pricing'

# Universal cost patterns for any AWS service
UNIVERSAL_COST_PATTERNS = {
    'usage_intensity': {
        'dev': {
            'utilization_factor': 0.05,    # 40 hours / 730 hours = ~5%
            'description': 'Intermittent development usage'
        },
        'test': {
            'utilization_factor': 0.16,    # 120 hours / 730 hours = ~16%
            'description': 'Regular testing cycles'
        },
        'production': {
            'utilization_factor': 1.0,     # 24/7 usage
            'description': 'Continuous production usage'
        },
        'enterprise': {
            'utilization_factor': 1.0,     # 24/7 usage
            'description': 'Enterprise-grade continuous usage'
        }
    },
    
    'complexity_multipliers': {
        'dev': 1.0,        # Basic configuration
        'test': 1.2,       # Some additional features
        'production': 2.5, # High availability, monitoring, backups
        'enterprise': 5.0  # Full enterprise features, compliance, etc.
    },
    
    'data_volume_multipliers': {
        'dev': 1.0,        # Minimal data
        'test': 2.0,       # Sample datasets
        'production': 10.0, # Real production data
        'enterprise': 25.0  # Large-scale enterprise data
    }
}

def lambda_handler(event, context):
    """
    Enhanced pricing calculator that uses comprehensive pricing data
    and universal pricing model for any AWS service.
    """
    
    try:
        logger.info(f"Pricing Calculator received event: {json.dumps(event)}")
        
        # Check if this is a Bedrock Agent invocation
        if 'agent' in event and 'actionGroup' in event:
            # Extract user request from Bedrock Agent format
            user_request = event.get('inputText', '')
            if not user_request and 'requestBody' in event:
                try:
                    request_body = event['requestBody']['content']['application/json']
                    properties = request_body.get('properties', [])
                    for prop in properties:
                        if prop.get('name') == 'user_request':
                            user_request = prop.get('value', '')
                            break
                except:
                    pass
            
            logger.info(f"Pricing Agent request: {user_request}")
            
            # Analyze requirements and calculate pricing
            service_analysis = analyze_requirements_with_bedrock(user_request)
            pricing_data = get_pricing_for_services(service_analysis)
            
            # FIXED: Format response for Bedrock Agent with correct apiPath
            return {
                'messageVersion': '1.0',
                'response': {
                    'actionGroup': event.get('actionGroup', 'pricing_calculator'),
                    'apiPath': event.get('apiPath', '/calculate-pricing'),  # CRITICAL FIX
                    'httpMethod': event.get('httpMethod', 'POST'),
                    'httpStatusCode': 200,
                    'responseBody': {
                        'application/json': {
                            'body': json.dumps(pricing_data)
                        }
                    }
                }
            }
        else:
            # Direct invocation (for testing)
            user_request = event.get('user_request', '')
            service_analysis = analyze_requirements_with_bedrock(user_request)
            pricing_data = get_pricing_for_services(service_analysis)
            
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Headers': 'Content-Type',
                    'Access-Control-Allow-Methods': 'POST, OPTIONS'
                },
                'body': json.dumps(pricing_data)
            }
            
    except Exception as e:
        logger.error(f"Error in pricing calculation: {str(e)}")
        return create_error_response(str(e), event)

def analyze_requirements_with_bedrock(user_request):
    """Use Bedrock to analyze user requirements and map to AWS services"""
    
    prompt = f"""
    You are an AWS solutions architect. Analyze this user request and provide a detailed breakdown of required AWS services.

    User Request: {user_request}

    Analyze the request and determine:
    1. What type of solution this is (web application, data pipeline, AI/ML, etc.)
    2. Which AWS services would be needed
    3. Estimated usage patterns and scale
    4. Architecture type (serverless, traditional, hybrid)

    For usage estimates, consider these patterns:
    - "development", "dev", "testing" → dev
    - "staging", "test", "qa" → test  
    - "production", "prod", "live" → production
    - "enterprise", "executive", "large-scale" → enterprise

    Return JSON format:
    {{
        "solution_description": "Brief description of the solution",
        "aws_services": [
            {{
                "service": "AWS Service Name",
                "component": "Specific component or instance type",
                "usage_estimate": "Description of expected usage",
                "justification": "Why this service is needed"
            }}
        ],
        "architecture_type": "serverless|traditional|hybrid",
        "scale_estimate": "small|medium|large",
        "region": "us-east-1",
        "assumptions": ["List of assumptions made"],
        "cost_drivers": ["Main factors that will drive costs"]
    }}
    """
    
    try:
        response = bedrock_client.invoke_model(
            modelId='anthropic.claude-3-haiku-20240307-v1:0',
            body=json.dumps({
                'anthropic_version': 'bedrock-2023-05-31',
                'max_tokens': 2000,
                'messages': [
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ]
            })
        )
        
        response_body = json.loads(response['body'].read())
        analysis_text = response_body['content'][0]['text']
        
        # Extract JSON from the response
        start_idx = analysis_text.find('{')
        end_idx = analysis_text.rfind('}') + 1
        
        if start_idx != -1 and end_idx != -1:
            json_str = analysis_text[start_idx:end_idx]
            analysis = json.loads(json_str)
            logger.info(f"Bedrock analysis: {analysis}")
            return analysis
        else:
            raise ValueError("Could not extract JSON from Bedrock response")
            
    except Exception as e:
        logger.error(f"Error in Bedrock analysis: {str(e)}")
        # Return a basic fallback analysis
        return {
            "solution_description": "Basic AWS solution",
            "aws_services": [
                {
                    "service": "Amazon EC2",
                    "component": "t3.micro",
                    "usage_estimate": "Low usage for basic compute",
                    "justification": "General purpose compute instance"
                },
                {
                    "service": "Amazon RDS",
                    "component": "db.t3.micro",
                    "usage_estimate": "Low usage for basic database",
                    "justification": "Managed database service"
                }
            ],
            "architecture_type": "traditional",
            "scale_estimate": "small",
            "region": "us-east-1",
            "assumptions": ["Basic usage patterns"],
            "cost_drivers": ["Compute hours", "Storage usage"]
        }

def get_pricing_for_services(service_analysis):
    """Get pricing for all services in the analysis"""
    
    services = service_analysis.get('aws_services', [])
    total_low = 0
    total_high = 0
    service_breakdowns = []
    
    for service_info in services:
        service_name = service_info.get('service', '')
        usage_estimate = service_info.get('usage_estimate', '')
        
        # Get pricing for this service
        pricing = get_service_pricing(service_name, usage_estimate)
        
        service_breakdowns.append({
            'service': service_name,
            'component': service_info.get('component', ''),
            'pricing': pricing,
            'justification': service_info.get('justification', '')
        })
        
        if 'low' in pricing and 'high' in pricing:
            total_low += pricing['low']
            total_high += pricing['high']
        else:
            # Fallback pricing
            fallback = get_fallback_service_pricing(service_name)
            service_breakdowns[-1]['pricing'] = fallback
            total_low += fallback['low']
            total_high += fallback['high']
    
    return {
        'solution_type': service_analysis.get('solution_description', 'AWS Solution'),
        'monthly_low': round(total_low, 2),
        'monthly_high': round(total_high, 2),
        'services': service_breakdowns,
        'assumptions': service_analysis.get('assumptions', []),
        'cost_drivers': service_analysis.get('cost_drivers', []),
        'architecture_type': service_analysis.get('architecture_type', 'hybrid'),
        'scale_estimate': service_analysis.get('scale_estimate', 'medium'),
        'region': service_analysis.get('region', 'us-east-1')
    }

def get_service_pricing(service_name, usage_estimate):
    """Get pricing for a specific service using hybrid approach"""
    
    # Step 1: Try to get real pricing data
    real_pricing = try_get_real_pricing(service_name, 'us-east-1')
    
    if real_pricing:
        # We have real pricing data
        for resource_name, price_info in real_pricing.items():
            if isinstance(price_info, dict) and any(key in price_info for key in ['price_per_hour', 'hourly_cost', 'monthly_cost']):
                logger.info(f"Using real pricing for {service_name}: {resource_name}")
            
            # Apply usage pattern to real pricing if needed
            if real_pricing.get('service_type') == 'instance_based':
                return apply_usage_pattern_to_real_pricing(service_name, price_info, usage_estimate)
            else:
                # Consumption-based services already have usage patterns built in
                return {
                    'low': round(price_info['monthly'] * 0.9, 2),
                    'high': round(price_info['monthly'] * 1.1, 2),
                    'unit': 'monthly',
                    'source': 'real_pricing',
                    'details': price_info
                }
    
    # Step 2: Fall back to universal model
    return calculate_universal_pricing(service_name, usage_estimate)

def try_get_real_pricing(service_name, region):
    """Try to get real pricing data from S3"""
    try:
        # Normalize service name for S3 key
        normalized_name = normalize_service_name(service_name)
        s3_key = f"{PROCESSED_PREFIX}/comprehensive-pricing-data-2025-08-05.json"
        
        obj = s3_client.get_object(Bucket=BUCKET_NAME, Key=s3_key)
        pricing_data = json.loads(obj['Body'].read())
        
        return pricing_data.get('services', {}).get(normalized_name)
        
    except Exception as e:
        logger.info(f"No real pricing data found for {service_name}: {str(e)}")
        return None

def apply_usage_pattern_to_real_pricing(service_name, price_info, usage_pattern):
    """Apply usage patterns to real AWS pricing data"""
    
    # Determine usage pattern
    usage_pattern_lower = usage_pattern.lower()
    if any(term in usage_pattern_lower for term in ['dev', 'development', 'testing']):
        pattern = 'dev'
    elif any(term in usage_pattern_lower for term in ['test', 'staging', 'qa']):
        pattern = 'test'
    elif any(term in usage_pattern_lower for term in ['enterprise', 'large-scale', 'executive']):
        pattern = 'enterprise'
    else:
        pattern = 'production'
    
    # Get base monthly cost
    base_monthly = price_info.get('price_per_hour', 0.1) * 730  # hours per month
    
    # Apply usage and complexity multipliers
    utilization_factor = UNIVERSAL_COST_PATTERNS['usage_intensity'][pattern]['utilization_factor']
    complexity_multiplier = UNIVERSAL_COST_PATTERNS['complexity_multipliers'][pattern]
    
    # For instance-based services, adjust for utilization and complexity
    adjusted_monthly = base_monthly * utilization_factor * complexity_multiplier
    
    return {
        'base_monthly': base_monthly,
        'utilization_factor': utilization_factor,
        'complexity_multiplier': complexity_multiplier,
        'low': round(adjusted_monthly * 0.8, 2),
        'high': round(adjusted_monthly * 1.2, 2),
        'unit': 'monthly',
        'pattern': pattern,
        'source': 'real_pricing_with_patterns'
    }

def calculate_universal_pricing(service_name, usage_estimate):
    """Universal pricing model that works for any AWS service"""
    
    # Determine service category
    service_category = categorize_service(service_name)
    
    # Determine usage pattern
    usage_pattern_lower = usage_estimate.lower()
    if any(term in usage_pattern_lower for term in ['dev', 'development', 'testing']):
        pattern = 'dev'
    elif any(term in usage_pattern_lower for term in ['test', 'staging', 'qa']):
        pattern = 'test'
    elif any(term in usage_pattern_lower for term in ['enterprise', 'large-scale', 'executive']):
        pattern = 'enterprise'
    else:
        pattern = 'production'
    
    # Base unit costs by category (monthly)
    base_costs = {
        'compute_intensive': 50,      # ~t3.medium equivalent
        'data_intensive': 30,         # Storage + processing
        'request_intensive': 15,      # API calls, requests
        'specialized_analytics': 100, # ML, AI services
        'managed_service': 25         # Basic managed services
    }
    
    base_unit_cost = base_costs.get(service_category, 25)
    
    # Apply usage patterns
    utilization_factor = UNIVERSAL_COST_PATTERNS['usage_intensity'][pattern]['utilization_factor']
    complexity_multiplier = UNIVERSAL_COST_PATTERNS['complexity_multipliers'][pattern]
    
    # Calculate final monthly cost
    if service_category in ['compute_intensive']:
        # For compute, apply utilization factor
        final_monthly = base_unit_cost * utilization_factor * complexity_multiplier
    else:
        # For other services, complexity is more important than utilization
        final_monthly = base_unit_cost * complexity_multiplier
    
    return {
        'service_category': service_category,
        'base_unit_cost': base_unit_cost,
        'utilization_factor': utilization_factor,
        'complexity_multiplier': complexity_multiplier,
        'low': round(final_monthly * 0.7, 2),
        'high': round(final_monthly * 1.3, 2),
        'unit': 'monthly',
        'pattern': pattern,
        'source': 'universal_model'
    }

def categorize_service(service_name):
    """Categorize AWS service for universal pricing"""
    service_lower = service_name.lower()
    
    # AI/ML and specialized analytics
    if any(term in service_lower for term in [
        'bedrock', 'sagemaker', 'comprehend', 'rekognition', 'textract',
        'textract', 'personalize', 'forecast', 'lookout', 'kendra', 'lex',
        'polly', 'transcribe', 'translate'
    ]):
        return 'specialized_analytics'
    
    # Data processing services
    if any(term in service_lower for term in [
        'glue', 'emr', 'kinesis', 'redshift', 'athena', 'opensearch',
        'elasticsearch', 'msk', 'kafka', 'databrew', 'dataexchange'
    ]):
        return 'data_intensive'
    
    # Compute services
    if any(term in service_lower for term in [
        'ec2', 'lambda', 'fargate', 'batch', 'lightsail', 'workspaces',
        'apprunner', 'compute'
    ]):
        return 'compute_intensive'
    
    # Request-based services
    if any(term in service_lower for term in [
        'api gateway', 'cloudfront', 'route53', 'ses', 'sns', 'sqs',
        'eventbridge', 'stepfunctions'
    ]):
        return 'request_intensive'
    
    # Everything else is a managed service
    return 'managed_service'

def normalize_service_name(service_name):
    """Convert service names to consistent S3 key format"""
    return service_name.lower().replace(' ', '').replace('amazon', '').replace('aws', '')

def create_error_response(error_message, event=None):
    """Create standardized error response"""
    if event and 'agent' in event:
        # Bedrock Agent format with correct apiPath
        return {
            'messageVersion': '1.0',
            'response': {
                'actionGroup': event.get('actionGroup', 'pricing_calculator'),
                'apiPath': event.get('apiPath', '/calculate-pricing'),  # CRITICAL FIX
                'httpMethod': event.get('httpMethod', 'POST'),
                'httpStatusCode': 500,
                'responseBody': {
                    'application/json': {
                        'body': json.dumps({'error': error_message})
                    }
                }
            }
        }
    else:
        # Direct invocation format
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': error_message})
        }

def get_fallback_service_pricing(service_name):
    """Fallback pricing when no real data is available"""
    return {
        'low': 10,
        'high': 50,
        'unit': 'monthly',
        'source': 'fallback',
        'note': f'Estimated pricing for {service_name}'
    }
