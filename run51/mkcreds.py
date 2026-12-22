import os
open('creds.txt','w').write('user: '+os.environ['WP_USER']+'\napp_password: '+os.environ['WP_APP_PASSWORD']+'\n')
