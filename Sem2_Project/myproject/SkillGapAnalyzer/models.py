from django.db import models
from django.utils import timezone
from django.db import models

class User(models.Model):
    full_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)

    education = models.CharField(max_length=100)
    interest_field = models.CharField(max_length=100)

    phone = models.CharField(max_length=15, null=True, blank=True)
    address = models.TextField(null=True, blank=True)

    ssc_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    hsc_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    degree_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    hobbies = models.TextField(null=True, blank=True)
    resume_file = models.FileField(upload_to='resumes/', null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name
    
class Project(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField()
    technologies = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return self.title
    
class Certification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    platform = models.CharField(max_length=100)
    year = models.IntegerField()

    def __str__(self):
        return self.name
    
class Skills(models.Model):
    skill_name = models.CharField(max_length=100)
    def __str__(self):
        return self.skill_name
    
class User_Skills(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skills, on_delete=models.CASCADE)
    def __str__(self):
        return f"{self.user.full_name} - {self.skill.skill_name}"
    
class Job_Roles(models.Model):
    role_name = models.CharField(max_length=100)
    def __str__(self):
        return self.role_name
    
class Job_Role_Skills(models.Model):
    job_role = models.ForeignKey(Job_Roles, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skills, on_delete=models.CASCADE)
    def __str__(self):
        return f"{self.job_role.role_name} - {self.skill.skill_name}"
    
class Skill_Gap_Analysis(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    job_role = models.ForeignKey(Job_Roles, on_delete=models.CASCADE)
    match_percentage = models.IntegerField()
    def __str__(self):
        return f"{self.user.full_name} - {self.job_role.role_name}"
    
class Recommendations(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE)

    role = models.ForeignKey(Job_Roles, on_delete=models.CASCADE)

    match_percentage = models.IntegerField()
    # created_at = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user.full_name} - {self.role.role_name}"

class Market_Trends(models.Model):
    skill = models.ForeignKey(Skills, on_delete=models.CASCADE)
    demand_percentage = models.IntegerField()
    avg_salary = models.DecimalField(max_digits=6, decimal_places=2)
    def __str__(self):
        return self.skill.skill_name
    
class Learning_Roadmap(models.Model):
    skill = models.ForeignKey(Skills, on_delete=models.CASCADE,null=True, blank=True)
    course_name = models.CharField(max_length=200,null=True, blank=True)
    platform = models.CharField(max_length=100,null=True, blank=True)
    duration_weeks = models.IntegerField()   

    def __str__(self):
        return self.skill.skill_name
    
class Completed_Courses(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE,null=True, blank=True)
    skill = models.ForeignKey(Skills, on_delete=models.CASCADE,null=True, blank=True)
    completed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.full_name} - {self.skill.skill_name}"
    
class Course_Progress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skills, on_delete=models.CASCADE)
    progress = models.IntegerField(default=0)  # 0 to 100

    def __str__(self):
        return f"{self.user.full_name} - {self.skill.skill_name}"
    