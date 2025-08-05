import json
import boto3
import logging
from datetime import datetime
from decimal import Decimal

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3_client = boto3.client('s3')

BUCKET_NAME = 'bedrock-artifacts-926942775727'
RAW_PREFIX = 'raw-pricing'
PROCESSED_PREFIX = 'processed-pricing'

# MVP: 4 representative instance types
MVP_INSTANCE_TYPES = {
    'small_dev': 't3.micro',      # Test/dev, small workloads
    'general_purpose': 'm5.large', # Production general workloads  
    'high_memory': 'r5.xlarge',   # Databases, analytics, caching
    'high_compute': 'c5.xlarge'   # CPU-intensive, HPC workloads
}

# Universal cost patterns that apply to any AWS service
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

# AWS service cost categories (every service fits into these)
SERVICE_COST_CATEGORIES = {
    'compute_intensive': {
        'base_unit_cost': 0.10,  # Per hour equivalent
        'description': 'CPU/memory intensive services'
    },
    'data_intensive': {
        'base_unit_cost': 0.05,  # Per GB processed
        'description': 'Data processing/storage services'
    },
    'request_intensive': {
        'base_unit_cost': 0.001, # Per 1000 requests
        'description': 'API/request-based services'
    },
    'specialized_analytics': {
        'base_unit_cost': 0.50,  # Premium analytics services
        'description': 'Advanced analytics and ML services'
    },
    'managed_service': {
        'base_unit_cost': 0.20,  # Managed service premium
        'description': 'Fully managed AWS services'
    }
}

def lambda_handler(event, context):
    """Process raw pricing data into standardized format"""
    
    try:
        logger.info("Starting pricing data processing")
        
        downloaded_services = event.get('downloaded_services', [])
        
        if not downloaded_services:
            logger.warning("No services to process")
            return {
                'statusCode': 200,
                'body': json.dumps({'message': 'No services to process'})
            }
        
        processed_services = []
        
        for service_info in downloaded_services:
            service_code = service_info['service']
            s3_key = service_info['s3_key']
            
            try:
                logger.info(f"Processing {service_code}...")
                
                # Download raw pricing data from S3
                raw_data = download_raw_pricing_data(s3_key)
                
                # Process based on service type
                if is_instance_based_service(service_code):
                    processed_data = process_instance_based_service(service_code, raw_data)
                else:
                    processed_data = process_consumption_based_service(service_code)
                
                # Save processed data to S3
                processed_key = f"{PROCESSED_PREFIX}/{service_code.lower()}-us-east-1.json"
                
                s3_client.put_object(
                    Bucket=BUCKET_NAME,
                    Key=processed_key,
                    Body=json.dumps(processed_data, indent=2, default=decimal_default),
                    ContentType='application/json',
                    Metadata={
                        'service': service_code,
                        'processed_date': datetime.now().isoformat(),
                        'source_key': s3_key
                    }
                )
                
                processed_services.append({
                    'service': service_code,
                    'processed_key': processed_key,
                    'pricing_entries': len(processed_data.get('pricing', {}))
                })
                
                logger.info(f"Successfully processed {service_code} with {processed_services[-1]['pricing_entries']} pricing entries")
                
            except Exception as e:
                logger.error(f"Error processing {service_code}: {str(e)}")
                continue
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Pricing processing completed successfully',
                'processed_services': len(processed_services),
                'services': [s['service'] for s in processed_services]
            })
        }
        
    except Exception as e:
        logger.error(f"Error in pricing processing: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

def download_raw_pricing_data(s3_key):
    """Download raw pricing data from S3"""
    try:
        response = s3_client.get_object(Bucket=BUCKET_NAME, Key=s3_key)
        return json.loads(response['Body'].read())
    except Exception as e:
        logger.error(f"Error downloading raw data from {s3_key}: {str(e)}")
        raise

def is_instance_based_service(service_code):
    """Determine if service uses instance-based pricing"""
    instance_based_services = [
        'AmazonEC2',
        'AmazonRDS', 
        'AmazonES',      # OpenSearch
        'AmazonSageMaker'
    ]
    return service_code in instance_based_services

def process_instance_based_service(service_code, raw_data):
    """Process instance-based services to unified format"""
    
    base_structure = {
        "last_updated": datetime.now().isoformat(),
        "service": get_service_display_name(service_code),
        "service_type": "instance_based",
        "disclaimer": "Estimates based on representative configurations",
        "pricing": {}
    }
    
    target_instances = list(MVP_INSTANCE_TYPES.values())
    
    # Extract pricing for target instances
    for product_sku, product in raw_data.get('products', {}).items():
        attrs = product.get('attributes', {})
        
        instance_type = get_instance_type_from_attributes(attrs, service_code)
        
        if (instance_type in target_instances and 
            should_include_instance(attrs, service_code)):
            
            # Extract on-demand pricing
            price_info = extract_on_demand_price(raw_data, product_sku)
            
            if price_info:
                use_case = get_use_case_for_instance(instance_type)
                
                base_structure['pricing'][use_case] = {
                    "configuration": format_instance_configuration(instance_type, attrs, service_code),
                    "hourly": price_info['hourly'],
                    "monthly": round(price_info['hourly'] * 24 * 30, 2),
                    "description": get_use_case_description(use_case)
                }
    
    return base_structure

def process_consumption_based_service(service_code):
    """Process consumption-based services with pre-calculated tiers"""
    
    base_structure = {
        "last_updated": datetime.now().isoformat(),
        "service": get_service_display_name(service_code),
        "service_type": "consumption_based",
        "disclaimer": "Estimates based on representative usage patterns",
        "pricing": {}
    }
    
    # Pre-calculated consumption tiers
    consumption_configs = {
        'AWSLambda': {
            'dev': {
                'config': '10K invocations/month, 128MB, 200ms avg',
                'monthly': 0.20,
                'description': 'Development and testing'
            },
            'test': {
                'config': '100K invocations/month, 256MB, 500ms avg',
                'monthly': 3.75,
                'description': 'Testing environments'
            },
            'production': {
                'config': '1M invocations/month, 512MB, 1s avg',
                'monthly': 83.33,
                'description': 'Production workloads'
            },
            'enterprise': {
                'config': '10M invocations/month, 1GB, 2s avg',
                'monthly': 1666.67,
                'description': 'Enterprise-scale processing'
            }
        },
        'AmazonDynamoDB': {
            'dev': {
                'config': '10K reads, 5K writes per month',
                'monthly': 0.63,
                'description': 'Development and testing'
            },
            'test': {
                'config': '100K reads, 50K writes per month',
                'monthly': 6.25,
                'description': 'Testing environments'
            },
            'production': {
                'config': '1M reads, 500K writes per month',
                'monthly': 62.50,
                'description': 'Production workloads'
            },
            'enterprise': {
                'config': '10M reads, 5M writes per month',
                'monthly': 625.00,
                'description': 'Enterprise-scale applications'
            }
        },
        'AmazonS3': {
            'dev': {
                'config': '1GB storage, 100 GET requests/month',
                'monthly': 0.025,
                'description': 'Development and testing'
            },
            'test': {
                'config': '10GB storage, 1K GET requests/month',
                'monthly': 0.25,
                'description': 'Testing environments'
            },
            'production': {
                'config': '100GB storage, 10K GET requests/month',
                'monthly': 2.50,
                'description': 'Production workloads'
            },
            'enterprise': {
                'config': '1TB storage, 100K GET requests/month',
                'monthly': 25.00,
                'description': 'Enterprise-scale storage'
            }
        }
    }
    
    service_configs = consumption_configs.get(service_code, {})
    
    for tier, data in service_configs.items():
        base_structure['pricing'][tier] = {
            "configuration": data['config'],
            "monthly": data['monthly'],
            "description": data['description']
        }
    
    return base_structure

def get_instance_type_from_attributes(attrs, service_code):
    """Extract instance type from product attributes"""
    instance_type_mappings = {
        'AmazonEC2': 'instanceType',
        'AmazonRDS': 'instanceType', 
        'AmazonES': 'instanceType',
        'AmazonSageMaker': 'instanceType'
    }
    
    attr_name = instance_type_mappings.get(service_code)
    return attrs.get(attr_name) if attr_name else None

def should_include_instance(attrs, service_code):
    """Apply service-specific filters for common configurations"""
    
    # Only include US East 1 for MVP
    if attrs.get('regionCode') != 'us-east-1':
        return False
    
    service_specific_filters = {
        'AmazonEC2': {
            'operatingSystem': 'Linux',
            'tenancy': 'Shared',
            'preInstalledSw': 'NA'
        },
        'AmazonRDS': {
            'engine': 'MySQL',
            'deploymentOption': 'Single-AZ'
        },
        'AmazonES': {
            'storageMedia': 'SSD'
        },
        'AmazonSageMaker': {
            'operation': 'RunInstance:ml'
        }
    }
    
    service_filters = service_specific_filters.get(service_code, {})
    for key, expected_value in service_filters.items():
        if attrs.get(key) != expected_value:
            return False
    
    return True

def extract_on_demand_price(raw_data, product_sku):
    """Extract on-demand hourly price from pricing data"""
    try:
        terms = raw_data.get('terms', {})
        on_demand_terms = terms.get('OnDemand', {})
        
        for term_key, term_data in on_demand_terms.items():
            if product_sku in term_key:
                price_dimensions = term_data.get('priceDimensions', {})
                
                for dimension_key, dimension_data in price_dimensions.items():
                    price_per_unit = dimension_data.get('pricePerUnit', {})
                    usd_price = price_per_unit.get('USD')
                    
                    if usd_price and usd_price != '0.0000000000':
                        return {
                            'hourly': float(usd_price),
                            'unit': dimension_data.get('unit', 'Hrs')
                        }
        
        return None
        
    except Exception as e:
        logger.error(f"Error extracting price for {product_sku}: {str(e)}")
        return None

def get_use_case_for_instance(instance_type):
    """Map instance type to use case category"""
    for use_case, target_instance in MVP_INSTANCE_TYPES.items():
        if instance_type == target_instance:
            return use_case
    return 'general_purpose'  # Default

def format_instance_configuration(instance_type, attrs, service_code):
    """Format instance configuration string"""
    vcpu = attrs.get('vcpu', 'N/A')
    memory = attrs.get('memory', 'N/A')
    
    if service_code == 'AmazonRDS':
        engine = attrs.get('engine', 'MySQL')
        return f"{instance_type} ({vcpu} vCPU, {memory}, {engine})"
    else:
        return f"{instance_type} ({vcpu} vCPU, {memory})"

def get_use_case_description(use_case):
    """Get human-readable description for use case"""
    descriptions = {
        'small_dev': 'Development/Testing workloads',
        'general_purpose': 'General production workloads',
        'high_memory': 'Memory-intensive applications',
        'high_compute': 'CPU-intensive processing'
    }
    return descriptions.get(use_case, 'Production workload')

def get_service_display_name(service_code):
    """Convert service code to display name"""
    display_names = {
        'AmazonEC2': 'Amazon EC2',
        'AmazonRDS': 'Amazon RDS',
        'AmazonES': 'Amazon OpenSearch Service',
        'AmazonSageMaker': 'Amazon SageMaker',
        'AWSLambda': 'AWS Lambda',
        'AmazonDynamoDB': 'Amazon DynamoDB',
        'AmazonS3': 'Amazon S3'
    }
    return display_names.get(service_code, service_code)

def decimal_default(obj):
    """JSON serializer for Decimal objects"""
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError
