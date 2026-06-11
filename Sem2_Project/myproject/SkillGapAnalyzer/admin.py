from django.contrib import admin
from .models import *

# username = admin
# email = admin@gmail.com
# password = admin@123

# Register your models here.
admin.site.register(User)
admin.site.register(Skills)
admin.site.register(User_Skills)
admin.site.register(Job_Roles)
admin.site.register(Job_Role_Skills)
admin.site.register(Skill_Gap_Analysis)
admin.site.register(Recommendations)
admin.site.register(Market_Trends)
admin.site.register(Learning_Roadmap)
