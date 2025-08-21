import re
from typing import Optional
from email_validator import validate_email as email_validate, EmailNotValidError

def validate_email(email: str) -> tuple[bool, Optional[str]]:
    """验证邮箱格式
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not email:
        return False, "邮箱不能为空"
    
    if len(email) > 255:
        return False, "邮箱长度不能超过255个字符"
    
    try:
        # 使用 email-validator 库进行验证
        valid = email_validate(email)
        return True, None
    except EmailNotValidError as e:
        return False, f"邮箱格式无效: {str(e)}"

def validate_password(password: str) -> tuple[bool, Optional[str]]:
    """验证密码强度
    
    密码要求:
    - 长度至少8个字符
    - 包含至少一个小写字母
    - 包含至少一个大写字母
    - 包含至少一个数字
    - 包含至少一个特殊字符
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not password:
        return False, "密码不能为空"
    
    if len(password) < 8:
        return False, "密码长度至少需要8个字符"
    
    if len(password) > 128:
        return False, "密码长度不能超过128个字符"
    
    # 检查是否包含小写字母
    if not re.search(r'[a-z]', password):
        return False, "密码必须包含至少一个小写字母"
    
    # 检查是否包含大写字母
    if not re.search(r'[A-Z]', password):
        return False, "密码必须包含至少一个大写字母"
    
    # 检查是否包含数字
    if not re.search(r'\d', password):
        return False, "密码必须包含至少一个数字"
    
    # 检查是否包含特殊字符
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "密码必须包含至少一个特殊字符 (!@#$%^&*(),.?\":{}|<>)"
    
    # 检查是否包含常见的弱密码模式
    weak_patterns = [
        r'123456',
        r'password',
        r'qwerty',
        r'abc123',
        r'admin',
        r'letmein'
    ]
    
    password_lower = password.lower()
    for pattern in weak_patterns:
        if re.search(pattern, password_lower):
            return False, "密码不能包含常见的弱密码模式"
    
    return True, None

def validate_display_name(display_name: str) -> tuple[bool, Optional[str]]:
    """验证显示名称
    
    显示名称要求:
    - 长度在2-50个字符之间
    - 只能包含字母、数字、中文、空格和常见标点符号
    - 不能以空格开头或结尾
    - 不能包含连续的空格
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not display_name:
        return False, "显示名称不能为空"
    
    # 去除首尾空格
    display_name = display_name.strip()
    
    if len(display_name) < 2:
        return False, "显示名称长度至少需要2个字符"
    
    if len(display_name) > 50:
        return False, "显示名称长度不能超过50个字符"
    
    # 检查是否包含非法字符
    # 允许：字母、数字、中文、空格、常见标点符号
    if not re.match(r'^[\w\u4e00-\u9fff\s\-_.()\[\]{}!@#$%^&*+=|\\:;"\',.<>?/~`]+$', display_name):
        return False, "显示名称只能包含字母、数字、中文、空格和常见标点符号"
    
    # 检查是否包含连续的空格
    if re.search(r'\s{2,}', display_name):
        return False, "显示名称不能包含连续的空格"
    
    # 检查是否包含敏感词汇
    sensitive_words = [
        'admin', 'administrator', 'root', 'system', 'null', 'undefined',
        'test', 'demo', 'guest', 'anonymous', 'bot', 'api'
    ]
    
    display_name_lower = display_name.lower()
    for word in sensitive_words:
        if word in display_name_lower:
            return False, f"显示名称不能包含敏感词汇: {word}"
    
    return True, None

def validate_room_name(room_name: str) -> tuple[bool, Optional[str]]:
    """验证房间名称
    
    房间名称要求:
    - 长度在1-100个字符之间
    - 只能包含字母、数字、中文、空格和常见标点符号
    - 不能以空格开头或结尾
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not room_name:
        return False, "房间名称不能为空"
    
    # 去除首尾空格
    room_name = room_name.strip()
    
    if len(room_name) < 1:
        return False, "房间名称不能为空"
    
    if len(room_name) > 100:
        return False, "房间名称长度不能超过100个字符"
    
    # 检查是否包含非法字符
    if not re.match(r'^[\w\u4e00-\u9fff\s\-_.()\[\]{}!@#$%^&*+=|\\:;"\',.<>?/~`]+$', room_name):
        return False, "房间名称只能包含字母、数字、中文、空格和常见标点符号"
    
    return True, None

def validate_message_content(content: str, max_length: int = 4000) -> tuple[bool, Optional[str]]:
    """验证消息内容
    
    消息内容要求:
    - 不能为空（去除空格后）
    - 长度不能超过指定限制
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not content:
        return False, "消息内容不能为空"
    
    # 去除首尾空格
    content = content.strip()
    
    if len(content) == 0:
        return False, "消息内容不能为空"
    
    if len(content) > max_length:
        return False, f"消息内容长度不能超过{max_length}个字符"
    
    return True, None

def validate_tenant_name(tenant_name: str) -> tuple[bool, Optional[str]]:
    """验证租户名称
    
    租户名称要求:
    - 长度在2-100个字符之间
    - 只能包含字母、数字、中文、空格、连字符和下划线
    - 不能以空格、连字符或下划线开头或结尾
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not tenant_name:
        return False, "租户名称不能为空"
    
    # 去除首尾空格
    tenant_name = tenant_name.strip()
    
    if len(tenant_name) < 2:
        return False, "租户名称长度至少需要2个字符"
    
    if len(tenant_name) > 100:
        return False, "租户名称长度不能超过100个字符"
    
    # 检查是否以连字符或下划线开头或结尾
    if tenant_name.startswith(('-', '_')) or tenant_name.endswith(('-', '_')):
        return False, "租户名称不能以连字符或下划线开头或结尾"
    
    # 检查是否包含非法字符
    if not re.match(r'^[\w\u4e00-\u9fff\s\-_]+$', tenant_name):
        return False, "租户名称只能包含字母、数字、中文、空格、连字符和下划线"
    
    return True, None

def validate_domain(domain: str) -> tuple[bool, Optional[str]]:
    """验证域名格式
    
    域名要求:
    - 符合标准域名格式
    - 长度在3-255个字符之间
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not domain:
        return False, "域名不能为空"
    
    domain = domain.strip().lower()
    
    if len(domain) < 3:
        return False, "域名长度至少需要3个字符"
    
    if len(domain) > 255:
        return False, "域名长度不能超过255个字符"
    
    # 域名格式验证
    domain_pattern = r'^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)*(localhost|[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)$'
    
    if not re.match(domain_pattern, domain):
        return False, "域名格式无效"
    
    return True, None

def sanitize_input(text: str, max_length: int = None) -> str:
    """清理输入文本
    
    - 去除首尾空格
    - 替换多个连续空格为单个空格
    - 移除控制字符
    - 限制长度
    
    Args:
        text: 输入文本
        max_length: 最大长度限制
    
    Returns:
        str: 清理后的文本
    """
    if not text:
        return ""
    
    # 去除首尾空格
    text = text.strip()
    
    # 替换多个连续空格为单个空格
    text = re.sub(r'\s+', ' ', text)
    
    # 移除控制字符（保留换行符和制表符）
    text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)
    
    # 限制长度
    if max_length and len(text) > max_length:
        text = text[:max_length]
    
    return text