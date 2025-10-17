import frappe, os
from botocore.exceptions import NoCredentialsError, ClientError
from silverblue_otp.awsBucket.configurations import s3, bucket_name, aws_region


@frappe.whitelist(allow_guest=True)
def upload_file_to_bucket(file=None):
    try:
        # ✅ Use provided file if passed, otherwise fallback to frappe.request
        uploaded_file = file or frappe.request.files.get("file")

        if not uploaded_file:
            return {"status": "error", "message": "No file uploaded"}

        filename = uploaded_file.filename
        file_data = uploaded_file.read()

        # Optional: Add folder or unique key to avoid overwrite
        s3_key = f"survey/{frappe.generate_hash(length=8)}_{filename}"

        s3.put_object(
            Bucket=bucket_name,
            Key=s3_key,
            Body=file_data,
            ContentType=uploaded_file.content_type,
        )

        file_url = f"https://{bucket_name}.s3.{aws_region}.amazonaws.com/{s3_key}"

        return {
            "status": "success",
            "file_url": file_url,
            "filename": filename
        }

    except Exception as e:
        frappe.log_error(f"S3 Upload Error: {str(e)}", "Upload File Error")
        return {"status": "error", "message": str(e)}



@frappe.whitelist(allow_guest=True)
def download_file_from_bucket(file_url):
    try:
        s3_key = file_url.replace(f"https://{bucket_name}.s3.amazonaws.com/", "")
        local_file_path = os.path.join(frappe.get_site_path("private", "files"), s3_key)
        os.makedirs(os.path.dirname(local_file_path), exist_ok=True)
        s3.download_file(bucket_name, s3_key, local_file_path)
        return {"status": "success", "local_file_path": local_file_path}
    except Exception as e:
        frappe.log_error(f"S3 Download Error: {str(e)}")
        return {"status": "error", "message": str(e)}
    

@frappe.whitelist(allow_guest=True)
def lead_files(fields):
    try:
        filename = fields.filename
        file_data = fields.read()
        s3.put_object(
            Bucket=bucket_name,
            Key=filename,
            Body=file_data,
            ContentType=fields.content_type,
        )
        file_url = f"https://{bucket_name}.s3.{aws_region}.amazonaws.com/{filename}"
        return {"status": "success", "file_url": file_url, "filename": filename}
    except Exception as e:
        frappe.log_error(f"S3 Upload Error: {str(e)}")
        return {"status": "error", "message": str(e)}