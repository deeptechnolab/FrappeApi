# import boto3, frappe

# aws_access_key_id = frappe.get_doc("S3 Bucket Settings").get_password("access_key")
# aws_secret_access_key = frappe.get_doc("S3 Bucket Settings").get_password("secret_key")
# aws_region = frappe.get_doc("S3 Bucket Settings").get_password("region")
# bucket_name = frappe.get_doc("S3 Bucket Settings").get_password("bucket_name")

# s3 = boto3.client(
#     "s3",
#     aws_access_key_id=aws_access_key_id,
#     aws_secret_access_key=aws_secret_access_key,
#     region_name=aws_region,
# )


import boto3
import frappe

aws_access_key_id = None
aws_secret_access_key = None
aws_region = "ap-south-1"
bucket_name = None
s3 = None

try:
    if frappe.db and frappe.db.exists("DocType", "S3 Bucket Settings"):
        # ✅ Use get_single for Single DocTypes
        s3_settings = frappe.get_single("S3 Bucket Settings")

        aws_access_key_id = s3_settings.get_password("access_key")
        aws_secret_access_key = s3_settings.get_password("secret_key")
        aws_region = s3_settings.region or aws_region
        bucket_name = s3_settings.bucket_name

        if aws_access_key_id and aws_secret_access_key and bucket_name:
            s3 = boto3.client(
                "s3",
                aws_access_key_id=aws_access_key_id,
                aws_secret_access_key=aws_secret_access_key,
                region_name=aws_region,
            )

except Exception:
    frappe.log_error(frappe.get_traceback(), "Failed to initialize S3 Configurations")


@frappe.whitelist()
def get_s3_config():
    """Return current S3 configuration (masked for security)."""
    return {
        "aws_access_key_id": aws_access_key_id,
        "aws_secret_access_key": (
            aws_secret_access_key[:4] + "****" if aws_secret_access_key else None
        ),
        "aws_region": aws_region,
        "bucket_name": bucket_name,
        "initialized": bool(s3),
    }
