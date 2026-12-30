# Изолированный режим проверки. Штатные настройки платформы не меняются.
from algorithm_site.settings import *
import os
os.environ['DISABLE_AUTO_POOL']='1'
ROOT_URLCONF='review_urls'
DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':BASE_DIR/'review.sqlite3'}}
ALLOWED_HOSTS=['127.0.0.1','localhost','testserver']
LOGIN_URL='/login/'
TEMPLATES[0]['DIRS']=[BASE_DIR/'ml_service',*TEMPLATES[0]['DIRS']]
SESSION_COOKIE_NAME='review_sessionid'
CSRF_COOKIE_NAME='review_csrftoken'
STATIC_ROOT=BASE_DIR/'ml_service'/'local'/'static'
MEDIA_ROOT=BASE_DIR/'ml_service'/'local'/'media'
MIDDLEWARE.insert(0,'review_urls.ReviewAccess')
