def format_otp_email(otp: str, user_name: str = "User") -> str:
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Your OTP Verification Code</title>
</head>
<body style="font-family: Arial, sans-serif; background-color: #f4f6f8; margin: 0; padding: 20px;">
  <div style="max-width: 500px; margin: 0 auto; background: #ffffff; padding: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
    <h2 style="color: #333333; margin-top: 0;">Password Reset Request</h2>
    <p style="color: #555555; font-size: 15px;">Hello <strong>{user_name}</strong>,</p>
    <p style="color: #555555; font-size: 15px;">You have requested to reset your password. Use the verification code below to proceed:</p>
    <div style="text-align: center; margin: 30px 0;">
      <span style="font-size: 32px; font-weight: bold; letter-spacing: 6px; color: #1a73e8; background: #e8f0fe; padding: 12px 24px; border-radius: 6px; display: inline-block;">{otp}</span>
    </div>
    <p style="color: #777777; font-size: 13px;">This code is valid for 5 minutes. If you did not request this, please ignore this email.</p>
    <hr style="border: none; border-top: 1px solid #eeeeee; margin: 20px 0;">
    <p style="color: #999999; font-size: 12px; margin: 0;">Minor Project Backend &bull; Automated Notification</p>
  </div>
</body>
</html>"""


def format_welcome_email(user_name: str = "User") -> str:
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Welcome to Our Platform</title>
</head>
<body style="font-family: Arial, sans-serif; background-color: #f4f6f8; margin: 0; padding: 20px;">
  <div style="max-width: 500px; margin: 0 auto; background: #ffffff; padding: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
    <h2 style="color: #1a73e8; margin-top: 0;">Welcome aboard, {user_name}!</h2>
    <p style="color: #555555; font-size: 15px;">Thank you for signing up. Your account has been created successfully.</p>
    <p style="color: #555555; font-size: 15px;">You can now log in and explore all the features.</p>
    <hr style="border: none; border-top: 1px solid #eeeeee; margin: 20px 0;">
    <p style="color: #999999; font-size: 12px; margin: 0;">Minor Project Backend &bull; Automated Notification</p>
  </div>
</body>
</html>"""


def format_password_reset_success_email(user_name: str = "User") -> str:
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Password Reset Successful</title>
</head>
<body style="font-family: Arial, sans-serif; background-color: #f4f6f8; margin: 0; padding: 20px;">
  <div style="max-width: 500px; margin: 0 auto; background: #ffffff; padding: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
    <h2 style="color: #34a853; margin-top: 0;">Password Reset Successful</h2>
    <p style="color: #555555; font-size: 15px;">Hello <strong>{user_name}</strong>,</p>
    <p style="color: #555555; font-size: 15px;">Your password has been reset successfully. You can now log in with your new password.</p>
    <p style="color: #777777; font-size: 13px;">If you did not perform this action, please contact support immediately.</p>
    <hr style="border: none; border-top: 1px solid #eeeeee; margin: 20px 0;">
    <p style="color: #999999; font-size: 12px; margin: 0;">Minor Project Backend &bull; Automated Notification</p>
  </div>
</body>
</html>"""
