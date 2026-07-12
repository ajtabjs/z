import time
import random
import string
import logging
import sys
import re
import html
from pathlib import Path
from playwright.sync_api import sync_playwright

from utils import ANTI_DETECTION_SCRIPT, BROWSER_ARGS, SELECTORS, take_screenshot, timing
from captcha_solver import CaptchaSolver
from config import CONFIG

root_logger = logging.getLogger()
root_logger.setLevel(logging.DEBUG)

console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(logging.Formatter('[%(asctime)s] %(message)s', datefmt='%H:%M:%S'))

main_log_handler = logging.FileHandler(CONFIG['log_file'], encoding='utf-8')
main_log_handler.setLevel(logging.INFO)
main_log_handler.setFormatter(logging.Formatter('[%(asctime)s] %(message)s', datefmt='%H:%M:%S'))

root_logger.handlers = [console_handler, main_log_handler]

logger = logging.getLogger(__name__)


FIRST_NAMES = [
    'James', 'Mary', 'Robert', 'Patricia', 'John', 'Jennifer', 'Michael', 'Linda',
    'David', 'Elizabeth', 'William', 'Barbara', 'Richard', 'Susan', 'Joseph', 'Jessica',
    'Thomas', 'Sarah', 'Charles', 'Karen', 'Christopher', 'Nancy', 'Daniel', 'Margaret',
    'Matthew', 'Lisa', 'Anthony', 'Betty', 'Mark', 'Sandra', 'Donald', 'Ashley',
    'Steven', 'Kimberly', 'Paul', 'Emily', 'Andrew', 'Donna', 'Joshua', 'Michelle',
    'Kenneth', 'Carol', 'Kevin', 'Amanda', 'Brian', 'Dorothy', 'George', 'Melissa',
    'Edward', 'Deborah', 'Ronald', 'Stephanie', 'Timothy', 'Rebecca', 'Jason', 'Sharon',
    'Jeffrey', 'Laura', 'Ryan', 'Cynthia', 'Jacob', 'Kathleen', 'Gary', 'Amy',
    'Nicholas', 'Shirley', 'Eric', 'Angela', 'Jonathan', 'Helen', 'Stephen', 'Anna',
    'Larry', 'Brenda', 'Justin', 'Pamela', 'Scott', 'Nicole', 'Brandon', 'Emma',
    'Benjamin', 'Samantha', 'Samuel', 'Katherine', 'Gregory', 'Christine', 'Frank', 'Debra',
    'Alexander', 'Rachel', 'Raymond', 'Catherine', 'Patrick', 'Carolyn', 'Jack', 'Janet',
    'Dennis', 'Ruth', 'Jerry', 'Maria', 'Tyler', 'Heather', 'Aaron', 'Diane',
    'Henry', 'Virginia', 'Douglas', 'Julie', 'Jose', 'Joyce', 'Peter', 'Victoria',
    'Adam', 'Olivia', 'Nathan', 'Kelly', 'Zachary', 'Christina', 'Walter', 'Lauren',
    'Kyle', 'Joan', 'Harold', 'Evelyn', 'Carl', 'Judith', 'Arthur', 'Andrea',
    'Gerald', 'Hannah', 'Roger', 'Megan', 'Keith', 'Cheryl', 'Jeremy', 'Jacqueline',
    'Terry', 'Martha', 'Lawrence', 'Gloria', 'Sean', 'Teresa', 'Christian', 'Ann',
    'Ethan', 'Sara', 'Austin', 'Madison', 'Joe', 'Frances', 'Albert', 'Kathryn',
    'Jesse', 'Janice', 'Willie', 'Jean', 'Billy', 'Abigail', 'Bryan', 'Alice',
    'Bruce', 'Judy', 'Jordan', 'Sophia', 'Dylan', 'Grace', 'Noah', 'Denise',
    'Alan', 'Amber', 'Ralph', 'Doris', 'Gabriel', 'Marilyn', 'Logan', 'Danielle',
    'Wayne', 'Beverly', 'Vincent', 'Isabella', 'Eugene', 'Theresa', 'Randy', 'Diana',
    'Harry', 'Natalie', 'Philip', 'Brittany', 'Louis', 'Charlotte', 'Bobby', 'Marie',
    'Johnny', 'Kayla', 'Mason', 'Alexis', 'Eduardo', 'Lori',
]

LAST_NAMES = [
    'Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis',
    'Rodriguez', 'Martinez', 'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson',
    'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin', 'Lee', 'Perez', 'Thompson',
    'White', 'Harris', 'Sanchez', 'Clark', 'Ramirez', 'Lewis', 'Robinson', 'Walker',
    'Young', 'Allen', 'King', 'Wright', 'Scott', 'Torres', 'Nguyen', 'Hill',
    'Flores', 'Green', 'Adams', 'Nelson', 'Baker', 'Hall', 'Rivera', 'Campbell',
    'Mitchell', 'Carter', 'Roberts', 'Gomez', 'Phillips', 'Evans', 'Turner', 'Diaz',
    'Parker', 'Cruz', 'Edwards', 'Collins', 'Reyes', 'Stewart', 'Morris', 'Morales',
    'Murphy', 'Cook', 'Rogers', 'Gutierrez', 'Ortiz', 'Morgan', 'Cooper', 'Peterson',
    'Bailey', 'Reed', 'Kelly', 'Howard', 'Ramos', 'Kim', 'Cox', 'Ward',
    'Richardson', 'Watson', 'Brooks', 'Chavez', 'Wood', 'James', 'Bennett', 'Gray',
    'Mendoza', 'Ruiz', 'Hughes', 'Price', 'Alvarez', 'Castillo', 'Sanders', 'Patel',
    'Myers', 'Long', 'Ross', 'Foster', 'Jimenez', 'Powell', 'Jenkins', 'Perry',
    'Russell', 'Sullivan', 'Bell', 'Coleman', 'Butler', 'Henderson', 'Barnes', 'Gonzales',
    'Fisher', 'Vasquez', 'Simmons', 'Romero', 'Jordan', 'Patterson', 'Alexander', 'Hamilton',
    'Graham', 'Reynolds', 'Griffin', 'Wallace', 'Moreno', 'West', 'Cole', 'Hayes',
    'Bryant', 'Herrera', 'Gibson', 'Ellis', 'Tran', 'Medina', 'Aguilar', 'Stevens',
    'Murray', 'Ford', 'Castro', 'Marshall', 'Owens', 'Harrison', 'Fernandez', 'Mcdonald',
    'Woods', 'Washington', 'Kennedy', 'Wells', 'Vargas', 'Henry', 'Chen', 'Freeman',
    'Webb', 'Tucker', 'Guzman', 'Burns', 'Crawford', 'Olson', 'Simpson', 'Porter',
    'Hunter', 'Gordon', 'Mendez', 'Silva', 'Shaw', 'Snyder', 'Mills', 'Pearson',
]


def generate_human_name() -> str:
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    return f"{first} {last}"


class MailTM:

    def __init__(self):
        import requests
        self.base_url = 'https://api.mail.tm'
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        self.account = None
        self.token = None
        self.email = None
        self.password = None

    def get_domain(self):
        try:
            resp = self.session.get(f'{self.base_url}/domains')
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list) and len(data) > 0:
                    first = data[0]
                    if isinstance(first, str):
                        return first
                    elif isinstance(first, dict):
                        return first.get('domain') or first.get('name')
                elif isinstance(data, dict):
                    member = data.get('hydra:member', [])
                    if member and len(member) > 0:
                        first = member[0]
                        if isinstance(first, str):
                            return first
                        elif isinstance(first, dict):
                            return first.get('domain') or first.get('name')
        except Exception as e:
            logger.warning(f"Error getting domains: {e}")

        return None

    def create_account(self):
        domain = self.get_domain()
        if not domain:
            logger.error("Could not fetch mail.tm domain")
            return False

        username = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))
        self.email = f"{username}@{domain}"
        self.password = ''.join(random.choices(string.ascii_letters + string.digits + '!@#$%^&*', k=16))

        payload = {
            'address': self.email,
            'password': self.password
        }

        try:
            resp = self.session.post(f'{self.base_url}/accounts', json=payload)
            if resp.status_code in [200, 201]:
                self.account = resp.json()
                logger.info(f"Created mail.tm account: {self.email}")
                return True
            else:
                logger.warning(f"Failed to create account on {domain}")
                return False
        except Exception as e:
            logger.error(f"Error creating mail.tm account: {e}")
            return False

    def get_token(self):
        if not self.email or not self.password:
            return None

        payload = {
            'address': self.email,
            'password': self.password
        }

        try:
            resp = self.session.post(f'{self.base_url}/token', json=payload)
            if resp.status_code == 200:
                data = resp.json()
                self.token = data.get('token')
                self.session.headers.update({
                    'Authorization': f'Bearer {self.token}'
                })
                logger.info(f"Got mail.tm token")
                return self.token
            else:
                logger.error(f"Failed to get mail.tm token: {resp.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error getting mail.tm token: {e}")
            return None

    def get_messages(self):
        if not self.token:
            return None
        try:
            resp = self.session.get(f'{self.base_url}/messages')
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list):
                    return data
                elif isinstance(data, dict) and data.get('hydra:member'):
                    return data['hydra:member']
                return data
            return None
        except:
            return None

    def get_message(self, message_id):
        if not self.token:
            return None
        try:
            resp = self.session.get(f'{self.base_url}/messages/{message_id}')
            return resp.json() if resp.status_code == 200 else None
        except:
            return None

    def get_verification_link(self, timeout=60):
        logger.info(f"Waiting for verification email (timeout: {timeout}s)...")

        start_time = time.time()
        while time.time() - start_time < timeout:
            messages = self.get_messages()

            if messages and isinstance(messages, list):
                for msg in messages:
                    subject = msg.get('subject', '').lower()
                    if 'verify' in subject or 'verification' in subject or 'confirm' in subject:
                        logger.info(f"Found verification email: {msg.get('subject')}")

                        full_msg = self.get_message(msg.get('id'))
                        if full_msg:
                            html_content = full_msg.get('html', [''])[0] if full_msg.get('html') else ''
                            if not html_content:
                                html_content = full_msg.get('htmlBody', [''])[0] if full_msg.get('htmlBody') else ''
                            text = full_msg.get('text', [''])[0] if full_msg.get('text') else ''
                            if not text:
                                text = full_msg.get('plainBody', [''])[0] if full_msg.get('plainBody') else ''

                            patterns = [
                                r'https://chat\.z\.ai/auth/verify_email\?[^\s"\']+',
                                r'https://chat\.z\.ai/verify[^\s"\']+',
                                r'https://[^\s"\']*verify[^\s"\']+',
                                r'http[s]?://[^\s"\']*verify[^\s"\']+',
                                r'http[s]?://[^\s"\']*confirm[^\s"\']+'
                            ]

                            for pattern in patterns:
                                matches = re.findall(pattern, html_content + text)
                                if matches:
                                    logger.info(f"Found verification link")
                                    return html.unescape(matches[0])
            time.sleep(2)

        logger.warning("Timeout waiting for verification email")
        return None


def signup(email, password, mail=None):
    logger.info(f"Starting: {email}")
    timing.start('total_signup')

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=CONFIG.get('headless', False),
                args=BROWSER_ARGS
            )

            context = browser.new_context(
                viewport={'width': CONFIG['viewport_width'], 'height': CONFIG['viewport_height']},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                locale='en-US',
                timezone_id='America/New_York'
            )

            page = context.new_page()
            page.add_init_script(ANTI_DETECTION_SCRIPT)

            try:
                timing.start('page_load')
                page.goto('https://chat.z.ai/auth', timeout=CONFIG['timeout'])
                timing.end('page_load')
                time.sleep(1.5)

                page.locator(SELECTORS['continue_with_email']).click()
                time.sleep(0.8)

                page.locator(SELECTORS['email_input']).fill(email)
                page.locator(SELECTORS['password_input']).fill(password)
                page.locator(SELECTORS['signup_button']).click()
                time.sleep(1.5)

                name = generate_human_name()
                logger.info(f"Using name: {name}")
                name_input = page.locator(SELECTORS['name_input'])
                if name_input.count() > 0:
                    name_input.fill(name)
                else:
                    page.locator('input[type="text"]').first.fill(name)

                page.locator(SELECTORS['create_account_button']).click()
                time.sleep(1.5)

                start_btn = page.locator(SELECTORS['captcha_start'])
                try:
                    start_btn.wait_for(state='visible', timeout=5000)
                    start_btn.click()
                    time.sleep(1)
                except:
                    logger.info("Captcha start button not found, maybe already visible")

                try:
                    page.locator(SELECTORS['slider']).wait_for(state='visible', timeout=5000)
                except:
                    logger.warning("Slider not visible, trying to proceed anyway")

                solver = CaptchaSolver(logger, CONFIG)
                result = solver.solve(page)

                if not result:
                    logger.error("Captcha failed")
                    take_screenshot(page, "captcha_failed")
                    browser.close()
                    return None

                if isinstance(result, str) and len(result) > 20:
                    logger.info(f"Captcha solved, got verification token")
                    time.sleep(1)

                time.sleep(1)

                try:
                    close_btn = page.locator(SELECTORS['close'])
                    if close_btn.count() > 0 and close_btn.is_visible():
                        close_btn.click()
                        time.sleep(0.5)
                        logger.info("Closed captcha overlay")
                except:
                    pass

                create_btn = page.locator(SELECTORS['create_account_button'])
                if create_btn.count() > 0 and create_btn.is_visible():
                    try:
                        create_btn.click()
                    except:
                        page.evaluate("document.querySelector('button:has-text(\"Create Account\")')?.click()")
                else:
                    page.keyboard.press("Enter")

                time.sleep(3)

                is_verify_screen = False
                current_url = page.url

                if 'verify_email' in current_url:
                    is_verify_screen = True
                else:
                    try:
                        is_verify_screen = page.evaluate("""
                            () => {
                                const text = (document.body?.innerText || '').toLowerCase();
                                if (text.includes('verify your email') ||
                                    text.includes('check your email') ||
                                    text.includes('press to verify') ||
                                    text.includes('verification link')) {
                                    return true;
                                }
                                return false;
                            }
                        """)
                    except:
                        pass

                if is_verify_screen:
                    logger.info("On verification page - need to verify email")

                    if mail:
                        logger.info("Checking temp email for verification link...")
                        verification_link = mail.get_verification_link(timeout=60)

                        if verification_link:
                            logger.info(f"Got verification link: {verification_link[:80]}...")

                            page.goto(verification_link, timeout=30000)
                            time.sleep(3)

                            try:
                                pass_inputs = page.locator('input[type="password"]')
                                pass_inputs.first.wait_for(state='visible', timeout=10000)

                                if pass_inputs.count() > 0:
                                    logger.info("Verification page requires setting a password. Filling forms...")

                                    count = pass_inputs.count()
                                    for i in range(count):
                                        pass_inputs.nth(i).fill(password)

                                    btn_clicked = False
                                    for btn_text in ["Complete Registration", "Verify", "Confirm", "Submit", "Continue", "Sign in", "Create Account"]:
                                        btn = page.locator(f'button:has-text("{btn_text}")')
                                        if btn.count() > 0 and btn.is_visible():
                                            btn.click()
                                            btn_clicked = True
                                            break

                                    if not btn_clicked:
                                        page.keyboard.press("Enter")

                                    logger.info("Submitted verification form. Waiting for backend to process...")
                            except Exception as e:
                                logger.debug(f"No form found or error filling form: {e}")

                            time.sleep(5)

                            page.goto('https://chat.z.ai/', timeout=30000)
                            time.sleep(3)

                            stored_token = page.evaluate("""
                                () => localStorage.getItem('token') || sessionStorage.getItem('token')
                            """)

                            if not stored_token or len(stored_token) <= 50:
                                logger.info("Token not found after verification. Trying manual login...")
                                page.goto('https://chat.z.ai/auth', timeout=30000)
                                time.sleep(2)
                                try:
                                    page.locator(SELECTORS['continue_with_email']).click()
                                    time.sleep(1)
                                    page.locator(SELECTORS['email_input']).fill(email)
                                    page.locator(SELECTORS['password_input']).fill(password)
                                    page.locator(SELECTORS['signin_button']).click()
                                    time.sleep(3)
                                except Exception as e:
                                    logger.debug(f"Login error: {e}")

                                try:
                                    page.wait_for_function("""
                                        () => {
                                            const t = localStorage.getItem('token') || sessionStorage.getItem('token');
                                            return t && t.length > 50;
                                        }
                                    """, timeout=10000)
                                except:
                                    pass

                                stored_token = page.evaluate("""
                                    () => localStorage.getItem('token') || sessionStorage.getItem('token')
                                """)

                            if stored_token and len(stored_token) > 50:
                                logger.info(f"Valid auth token found in storage!")
                                browser.close()
                                return stored_token

                            logger.warning("Email verified, but could not extract token automatically.")
                        else:
                            logger.warning("Could not get verification link from temp email")
                    else:
                        logger.warning("No temp email client provided to fetch link")

                    browser.close()
                    return {'needs_verification': True, 'email': email, 'password': password}

                try:
                    page.wait_for_url('**/chat/**', timeout=10000)
                except:
                    pass

                stored_token = page.evaluate("""
                    () => localStorage.getItem('token') || sessionStorage.getItem('token')
                """)

                if stored_token and len(stored_token) > 50:
                    logger.info(f"Valid auth token found in storage")
                    browser.close()
                    return stored_token

                browser.close()
                return None

            except Exception as e:
                logger.error(f"Error: {e}")
                take_screenshot(page, "error")
                try:
                    browser.close()
                except:
                    pass
                return None

    except Exception as e:
        logger.error(f"Browser launch error: {e}")
        return None


def main():
    print("\n" + "="*50)
    print("Z.ai Auto Signup with mail.tm")
    print("="*50)

    mail = MailTM()
    if not mail.create_account():
        print("Failed to create mail.tm account")
        return

    email = mail.email
    password = mail.password

    if not mail.get_token():
        print("Failed to get mail.tm token")
        return

    count = CONFIG.get('count', 1)

    logger.info(f"Email: {email}")
    logger.info(f"Password: {password}")
    logger.info(f"Count: {count}")
    logger.info(f"Headless: {CONFIG.get('headless', False)}")
    logger.info("="*50)

    success = 0
    verification_needed = 0
    Path('output').mkdir(exist_ok=True)

    for i in range(count):
        logger.info(f"\nAccount {i+1}/{count}")

        if count > 1 and i > 0:
            mail = MailTM()
            if not mail.create_account():
                logger.error("Failed to create new mail.tm account")
                continue
            if not mail.get_token():
                logger.error("Failed to get mail.tm token")
                continue
            email = mail.email
            password = mail.password
            logger.info(f"Email: {email}")

        result = signup(email, password, mail)

        if result:
            if isinstance(result, dict) and result.get('needs_verification'):
                verification_needed += 1
                with open('output/accounts.txt', 'a') as f:
                    f.write(f"{email}:{password}:VERIFICATION_NEEDED\n")
                logger.info(f"Account {i+1} needs verification: {email}")
            else:
                success += 1
                token = result if isinstance(result, str) else "SUCCESS"
                token_display = token[:50] + "..." if len(token) > 50 else token
                with open('output/accounts.txt', 'a') as f:
                    f.write(f"{email}:{password}:{token}\n")
                logger.info(f"Account {i+1} created with token: {token_display}")

        if i < count - 1:
            time.sleep(2)

    logger.info(f"\n{success} fully created, {verification_needed} need verification")
    print(f"\n{success} fully created")
    print(f"{verification_needed} need email verification")
    print(f"output/accounts.txt")
    print(f"{CONFIG['log_file']}")
    print(timing.summary())


if __name__ == "__main__":
    main()
