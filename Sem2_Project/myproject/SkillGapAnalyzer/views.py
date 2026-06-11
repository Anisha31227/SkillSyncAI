from django.shortcuts import render,redirect
import io
import spacy
from django.http import HttpResponse
from django.template.loader import render_to_string
from decimal import Decimal, InvalidOperation
from .models import User,Skills,User_Skills,Job_Role_Skills,Job_Roles,Recommendations,Learning_Roadmap,Market_Trends,Completed_Courses,Course_Progress,Project,Certification
from django.contrib.auth.hashers import make_password,check_password
from .utils import extract_resume_text, extract_skills_from_text
from pdfminer.high_level import extract_text
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

# Create your views here.
#Homepage
def homepage(request):
    return render(request, 'homepage.html')

#Signup
def signup(request):
    if request.method == "POST":
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        education = request.POST.get('education')
        address = request.POST.get('address')
        interest = request.POST.get('interest')
        phone = request.POST.get('phone')
        degree_percentage = request.POST.get('degree_percentage')

        errors = []

        # Phone validation (exactly 10 digits)
        if phone:
            if not phone.isdigit():
                errors.append("Phone must contain only digits.")
            elif len(phone) != 10:
                errors.append("Phone must be exactly 10 digits long.")

        # Degree percentage validation (0-100)
        if degree_percentage:
            try:
                degree_percentage = float(degree_percentage)
                if not (0 <= degree_percentage <= 100):
                    errors.append("Degree percentage must be between 0 and 100.")
            except ValueError:
                errors.append("Degree percentage must be a number.")

        # If errors exist, show form with errors
        if errors:
            return render(request, 'signup.html', {'errors': errors})

        # Hash password
        hashed_password = make_password(password)

        # Save user
        user = User(
            full_name=full_name,
            email=email,
            address=address,
            password_hash=hashed_password,
            education=education,
            interest_field=interest,
            phone=phone,
            degree_percentage=degree_percentage if degree_percentage else None
        )
        user.save()
        return redirect('/login')

    return render(request, 'signup.html')

#Login 
def login(request):
    if request.method == "POST":
        email = request.POST['email']
        password = request.POST['password']
        try:
            user = User.objects.get(email=email)
            if check_password(password,user.password_hash):
                request.session['user_id'] = user.id
                return redirect('/dashboard')
            else:
                return render(request,'login.html',{'error':'Invalid Password'})
        except:
            return render(request,'login.html',{'error':'User not found'})
    return render(request,'login.html')

#Forgot Password
def forgot_password(request):

    if request.method == "POST":

        email = request.POST['email']
        new_password = request.POST['password']

        try:
            user = User.objects.get(email=email)
            user.password_hash = make_password(new_password)
            user.save()
            return render(request,'login.html',{'error':'Password Updated. Please Login'})
        except User.DoesNotExist:
            return render(request,'forgot_password.html',{'error':'Email not registered'})
        
    return render(request,'forgot_password.html')

def profile(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return redirect('/login')

    user = User.objects.get(id=user_id)

    if request.method == "POST":
        user.full_name = request.POST.get('full_name')
        user.phone = request.POST.get('phone')
        user.address = request.POST.get('address')
        user.education = request.POST.get('education')
        user.interest_field = request.POST.get('interest')

        degree = request.POST.get('degree_percentage')
        user.degree_percentage = degree if degree else None

        user.save()
        return redirect('/profile')

    return render(request, 'profile.html', {'user': user})
 
def dashboard(request):

    user_id = request.session.get('user_id')

    if not user_id:
        return redirect('/login')

    user = User.objects.get(id=user_id)

    # USER SKILLS
    user_skills = User_Skills.objects.filter(user=user)
    user_skill_list = [s.skill.skill_name.lower() for s in user_skills]
    total_skills = len(user_skill_list)

    # 🔥 TRY TO GET RECOMMENDATION FROM DB
    recommendation = Recommendations.objects.filter(user=user).order_by('-match_percentage').first()

    # If recommendation exists → use DB
    if recommendation:

        best_role = recommendation.role
        best_match = recommendation.match_percentage

        # Get missing skills
        role_skills = Job_Role_Skills.objects.filter(job_role=best_role)
        role_skill_list = [rs.skill.skill_name.lower() for rs in role_skills]

        missing_skills = list(set(role_skill_list) - set(user_skill_list))

    else:
        # 🔁 FALLBACK (if no recommendation yet)

        roles = Job_Roles.objects.all()

        best_role = None
        best_match = 0
        missing_skills = []

        for role in roles:

            role_skills = Job_Role_Skills.objects.filter(job_role=role)
            role_skill_list = [rs.skill.skill_name.lower() for rs in role_skills]

            matched = list(set(user_skill_list) & set(role_skill_list))
            missing = list(set(role_skill_list) - set(user_skill_list))

            if len(role_skill_list) > 0:
                match_percent = int((len(matched) / len(role_skill_list)) * 100)
            else:
                match_percent = 0

            if match_percent > best_match:
                best_match = match_percent
                best_role = role
                missing_skills = missing

    context = {
        'user': user,
        'skills': user_skills,
        'total_skills': total_skills,
        'recommended_career': best_role.role_name if best_role else "No Recommendation",
        'skill_match': best_match,
        'missing_skills': Skills.objects.filter(skill_name__in=missing_skills)
    }

    return render(request, 'dashboard.html', context)

def upload_resume(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('/login')

    user = User.objects.get(id=user_id)

    if request.method == "POST":
        resume = request.FILES.get('resume')
        if not resume:
            return render(request, 'upload_resume.html', {'error': 'Please upload a resume file'})

        # Save the uploaded file to the FileField
        user.resume_file.save(resume.name, resume, save=True)  # save=True ensures it's saved immediately

        # Now you can access the path
        file_path = user.resume_file.path

        # Extract text from resume
        resume_text = extract_resume_text(file_path)

        # Extract skills
        extracted_skills = extract_skills_from_text(resume_text)
        print("Extracted skills:", extracted_skills)

        # Clear old skills
        User_Skills.objects.filter(user=user).delete()

        # Save extracted skills
        for skill in extracted_skills:
            if isinstance(skill, str):
                skill_obj, _ = Skills.objects.get_or_create(
                    skill_name=skill.strip().lower()
                )
            else:
                skill_obj = skill

            User_Skills.objects.get_or_create(user=user, skill=skill_obj)

        return redirect('/dashboard')

    return render(request, 'upload_resume.html')

def skill_gap_analysis(request):

    user_id = request.session.get('user_id')

    # User skills
    user_skills = User_Skills.objects.filter(user_id=user_id)

    user_skill_list = []

    for s in user_skills:
        user_skill_list.append(s.skill.skill_name.lower())

    results = []

    roles = Job_Roles.objects.all()

    for role in roles:

        role_skills = Job_Role_Skills.objects.filter(job_role=role)

        role_skill_list = []

        for rs in role_skills:
            role_skill_list.append(rs.skill.skill_name.lower())

        matched = []
        missing = []

        for skill in role_skill_list:

            if skill in user_skill_list:
                matched.append(skill)
            else:
                missing.append(skill)

        # Match percentage

        if len(role_skill_list) > 0:
            match_percent = int((len(matched) / len(role_skill_list)) * 100)
        else:
            match_percent = 0

        # Color Logic

        if match_percent < 40:
            color = "red"

        elif match_percent < 70:
            color = "orange"

        else:
            color = "green"

        results.append({
         'role': role.role_name,
        'required': role_skill_list,
        'your': matched,   # ✅ CHANGE HERE
        'missing': missing,
        'match': match_percent,
        'color': color
            })

    return render(request,'skill_gap.html',{'results':results})

def career_recommendation(request):

    user_id = request.session.get('user_id')

    if not user_id:
        return redirect('/login')

    user = User.objects.get(id=user_id)

    user_skills = User_Skills.objects.filter(user=user)
    user_skill_list = [s.skill.skill_name.lower() for s in user_skills]

    roles = Job_Roles.objects.all()

    # 🔥 CLEAR OLD DATA
    Recommendations.objects.filter(user=user).delete()

    best_role = None
    best_match = 0

    for role in roles:

        role_skills = Job_Role_Skills.objects.filter(job_role=role)
        role_skill_list = [r.skill.skill_name.lower() for r in role_skills]

        matched = list(set(user_skill_list) & set(role_skill_list))

        if len(role_skill_list) > 0:
            match_percent = int((len(matched) / len(role_skill_list)) * 100)
        else:
            match_percent = 0

        # 🔥 SAVE MULTIPLE ROLES
        if match_percent > 30:

            Recommendations.objects.create(
                user=user,
                role=role,
                match_percentage=match_percent
            )

        # BEST ROLE (for display)
        if match_percent > best_match:
            best_match = match_percent
            best_role = role

    context = {
        'role': best_role,
        'match': best_match
    }

    return render(request, 'career_recommendation.html', context)

def learning_roadmap(request):

    user_id = request.session.get('user_id')

    if not user_id:
        return redirect('/login')

    user = User.objects.get(id=user_id)

    all_roles = Job_Roles.objects.all()
    user_skills = set(User_Skills.objects.filter(user=user).values_list('skill', flat=True))

    roles_with_match = []

    for role in all_roles:

        required_skills = set(
            Job_Role_Skills.objects.filter(job_role=role).values_list('skill', flat=True)
        )

        if required_skills:
            match = int((len(user_skills & required_skills) / len(required_skills)) * 100)
        else:
            match = 0

        roles_with_match.append({
            'role': role,
            'match': match
        })

    roles_with_match.sort(key=lambda x: x['match'], reverse=True)

    return render(request, 'learning_roles.html', {
        'roles_with_match': roles_with_match
    })

def role_roadmap(request, role_id):

    user_id = request.session.get('user_id')

    if not user_id:
        return redirect('/login')

    user = User.objects.get(id=user_id)
    role = Job_Roles.objects.get(id=role_id)

    required_skills = Job_Role_Skills.objects.filter(
        job_role=role
    ).values_list('skill', flat=True)

    user_skills = User_Skills.objects.filter(
        user=user
    ).values_list('skill', flat=True)

    missing_skills = set(required_skills) - set(user_skills)

    # 🔥 MATCH CALCULATION ADD
    required_skills_set = set(required_skills)
    user_skills_set = set(user_skills)

    if required_skills_set:
        match_percentage = int(
            (len(user_skills_set & required_skills_set) / len(required_skills_set)) * 100
        )
    else:
        match_percentage = 0

    courses = Learning_Roadmap.objects.filter(
        skill__in=required_skills
    ).order_by('duration_weeks')

    progress_data = Course_Progress.objects.filter(user=user)
    progress_dict = {p.skill.id: p.progress for p in progress_data}

    context = {
        'role': role,
        'courses': courses,
        'missing_skills': Skills.objects.filter(id__in=missing_skills),
        'completed_skills': set(user_skills),
        'progress_dict': progress_dict,
        'match_percentage': match_percentage   # 🔥 ADD THIS
    }

    return render(request, 'learning_roadmap.html', context)

def complete_course(request, skill_id):

    if request.method == "POST":

        user_id = request.session.get('user_id')

        if not user_id:
            return redirect('/login')

        user = User.objects.get(id=user_id)
        skill = Skills.objects.get(id=skill_id)

        # Add skill to user
        User_Skills.objects.get_or_create(
            user=user,
            skill=skill
        )

    return redirect(request.META.get('HTTP_REFERER'))

def update_progress(request, skill_id):

    if request.method == "POST":

        user_id = request.session.get('user_id')

        if not user_id:
            return redirect('/login')

        user = User.objects.get(id=user_id)
        skill = Skills.objects.get(id=skill_id)

        progress_obj, created = Course_Progress.objects.get_or_create(
            user=user,
            skill=skill
        )

        # increase progress
        progress_obj.progress += 25

        if progress_obj.progress > 100:
            progress_obj.progress = 100

        progress_obj.save()

        # 🔥 जब 100% complete
        if progress_obj.progress == 100:
            User_Skills.objects.get_or_create(user=user, skill=skill)

    return redirect(request.META.get('HTTP_REFERER'))

def market_trends(request):

    trends = Market_Trends.objects.all()

    context = {
        'trends': trends
    }
    return render(request,'market_trends.html',context)


def resume_form(request):
    user = User.objects.get(id=request.session['user_id'])

    if request.method == "POST":
        # Save only what the form collects
        user.hobbies = request.POST.get('hobbies')

        # SSC & HSC percentages
        def parse_decimal(value):
            try:
                return Decimal(value) if value else None
            except InvalidOperation:
                return None

        user.ssc_percentage = parse_decimal(request.POST.get('ssc_percentage'))
        user.hsc_percentage = parse_decimal(request.POST.get('hsc_percentage'))
        user.save()

        # Handle skills (display only)
        skills_input = request.POST.get('skills')
        skills_list = [s.strip() for s in skills_input.split(',')] if skills_input else []

        # Handle projects
        projects_input = request.POST.get('projects')
        projects_list = []
        if projects_input:
            for p in projects_input.split(','):
                try:
                    title, desc, tech = p.split('|')
                    Project.objects.create(user=user, title=title.strip(), description=desc.strip(), technologies=tech.strip())
                    projects_list.append({'title': title.strip(), 'description': desc.strip(), 'technologies': tech.strip()})
                except:
                    pass

        # Handle certifications
        cert_input = request.POST.get('certifications')
        cert_list = []
        if cert_input:
            for c in cert_input.split(','):
                try:
                    name, platform, year = c.split('|')
                    Certification.objects.create(user=user, name=name.strip(), platform=platform.strip(), year=int(year))
                    cert_list.append({'name': name.strip(), 'platform': platform.strip(), 'year': year.strip()})
                except:
                    pass

        # Store in session for resume generation
        request.session['skills'] = skills_list
        request.session['projects'] = projects_list
        request.session['certifications'] = cert_list

        return redirect('generate_resume', user_id=user.id)

    return render(request, "resume_form.html", {'user': user})

def generate_resume(request, user_id):
    user = User.objects.get(id=user_id)
    projects = Project.objects.filter(user=user)
    certifications = Certification.objects.filter(user=user)

    # Use interest_field or session skills
    skills = request.session.get('skills') or ([s.strip() for s in user.interest_field.split(',')] if user.interest_field else [])

    # Profile summary (you can also auto-generate from user data)
    summary = getattr(user, 'profile_summary', f"Motivated {user.education} student with strong interest in {user.interest_field}. skilled in {', '.join(skills[:5])}. Passionate about building projects and learning new technologies")

    return render(request, "resume_template.html", {
        'user': user,
        'skills': skills,
        'projects': projects,
        'certifications': certifications,
        'summary': summary
    })

def logout_view(request):
    request.session.flush()  # clears session
    return redirect('/')     # go to homepage

def delete_account(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('/login')
    user = User.objects.get(id=user_id)
    # optional: delete file
    if user.resume_file:
        user.resume_file.delete()
    user.delete()   # 🔥 MAIN LINE
    request.session.flush()  # logout
    return redirect('/')


# Load NLP Model (Handles installation if missing)
try:
    nlp = spacy.load("en_core_web_sm")
except:
    import os
    os.system("python -m spacy download en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

# --- DYNAMIC QUESTION BANK (10 Questions Per Role) ---
QUESTION_MASTER = {
    "Java Developer": [
        {"q": "Which keyword is used for inheritance in Java?", "options": ["implements", "extends", "inherits", "using"], "ans": "extends", "topic": "Java Inheritance"},
        {"q": "What is the default value of an Object reference?", "options": ["0", "undefined", "null", "false"], "ans": "null", "topic": "Java Basics"},
        {"q": "Which memory stores objects in Java?", "options": ["Stack", "Heap", "Register", "Cache"], "ans": "Heap", "topic": "JVM Memory"},
        {"q": "Which is NOT a primitive type?", "options": ["int", "boolean", "String", "char"], "ans": "String", "topic": "Data Types"},
        {"q": "Access modifier for 'within class only'?", "options": ["public", "protected", "default", "private"], "ans": "private", "topic": "Encapsulation"},
        {"q": "Superclass of all Java classes?", "options": ["String", "Object", "Main", "System"], "ans": "Object", "topic": "Class Hierarchy"},
        {"q": "Collection for unique elements only?", "options": ["List", "Set", "Vector", "ArrayList"], "ans": "Set", "topic": "Collections"},
        {"q": "Can we override a static method?", "options": ["Yes", "No", "Depends on JVM", "In Interfaces"], "ans": "No", "topic": "Polymorphism"},
        {"q": "Keyword for constant variables?", "options": ["static", "final", "const", "fixed"], "ans": "final", "topic": "Keywords"},
        {"q": "How to handle runtime errors?", "options": ["if-else", "try-catch", "do-while", "throws"], "ans": "try-catch", "topic": "Exception Handling"}
    ],
    "Python Full Stack Developer": [
    {"q": "Which language is used for backend?", "options": ["Python", "HTML", "CSS", "JS"], "ans": "Python", "topic": "Backend"},
    {"q": "Which framework is used for Python web apps?", "options": ["Django", "React", "Bootstrap", "Flask"], "ans": "Django", "topic": "Framework"},
    {"q": "Which is used for frontend styling?", "options": ["CSS", "Python", "SQL", "JSON"], "ans": "CSS", "topic": "Frontend"},
    {"q": "React is used for?", "options": ["Frontend UI", "Database", "Server", "Routing"], "ans": "Frontend UI", "topic": "Frontend"},
    {"q": "HTTP method to fetch data?", "options": ["GET", "POST", "PUT", "DELETE"], "ans": "GET", "topic": "HTTP Methods"},
    {"q": "Database to store structured data?", "options": ["SQL", "HTML", "CSS", "JS"], "ans": "SQL", "topic": "Database"},
    {"q": "Which is used for asynchronous requests in JS?", "options": ["AJAX", "HTML", "CSS", "SQL"], "ans": "AJAX", "topic": "JS"},
    {"q": "Command to create virtual environment?", "options": ["python -m venv env", "pip install env", "django startproject", "npm init"], "ans": "python -m venv env", "topic": "Python Env"},
    {"q": "Default template engine in Django?", "options": ["Django Template", "Jinja", "React JSX", "Handlebars"], "ans": "Django Template", "topic": "Django Templates"},
    {"q": "How to start Django server?", "options": ["python manage.py runserver", "python server.py", "django startserver", "npm start"], "ans": "python manage.py runserver", "topic": "Django Commands"},
    {"q": "Which HTTP status code means success?", "options": ["200", "404", "500", "302"], "ans": "200", "topic": "HTTP Status"},
    {"q": "Which Python library for REST API?", "options": ["Django REST Framework", "React", "Flask SQL", "Bootstrap"], "ans": "Django REST Framework", "topic": "API"},
    {"q": "Which JS library for UI components?", "options": ["React", "Django", "Python", "SQL"], "ans": "React", "topic": "Frontend JS"},
    {"q": "Command to install packages in Python?", "options": ["pip install package", "npm install package", "python add package", "django install"], "ans": "pip install package", "topic": "Python Pip"},
    {"q": "File to define Django models?", "options": ["models.py", "views.py", "urls.py", "settings.py"], "ans": "models.py", "topic": "Django Models"}
],
  "Web Developer": [
    # {"q": "Largest heading tag in HTML?", "options": ["<h6>", "<head>", "<h1>", "<heading>"], "ans": "<h1>", "topic": "HTML"},
    {"q": "Which tag is used for hyperlink?", "options": ["<link>", "<a>", "<href>", "<url>"], "ans": "<a>", "topic": "HTML Tags"},
    {"q": "What does CSS stand for?", "options": ["Creative", "Cascading", "Computer", "Colorful"], "ans": "Cascading", "topic": "CSS"},
    {"q": "Property for background color in CSS?", "options": ["color", "bgcolor", "background-color", "fill"], "ans": "background-color", "topic": "CSS Styling"},
    {"q": "Z-index is used for?", "options": ["Zoom", "Stacking", "Size", "Alignment"], "ans": "Stacking", "topic": "CSS Layout"},
    {"q": "HTTP method to fetch data?", "options": ["GET", "POST", "PUT", "DELETE"], "ans": "GET", "topic": "HTTP Methods"},
    {"q": "HTTP method to update data?", "options": ["GET", "POST", "PUT", "DELETE"], "ans": "PUT", "topic": "HTTP Methods"},
    {"q": "Default HTTP port?", "options": ["443", "21", "8080", "80"], "ans": "80", "topic": "Protocols"},
    {"q": "Keyword for block-scoped variable in JS?", "options": ["var", "let", "global", "dim"], "ans": "let", "topic": "JS ES6"},
    {"q": "React is developed by?", "options": ["Google", "Microsoft", "Meta", "Twitter"], "ans": "Meta", "topic": "React"},
    # {"q": "React passes data to components using?", "options": ["State", "Props", "Keys", "Refs"], "ans": "Props", "topic": "React"},
    {"q": "Which is used for unique collection in JS?", "options": ["Array", "Object", "Set", "Map"], "ans": "Set", "topic": "JS Collections"},
    {"q": "How to handle JS asynchronous calls?", "options": ["Callbacks", "Loops", "Variables", "CSS"], "ans": "Callbacks", "topic": "JS Async"},
    # {"q": "Which framework for backend with Python?", "options": ["Django", "React", "Bootstrap", "jQuery"], "ans": "Django", "topic": "Backend"},
    # {"q": "Default template engine in Django?", "options": ["Django Template", "Jinja", "React JSX", "Handlebars"], "ans": "Django Template", "topic": "Django Templates"}
]
}

TOPIC_VIDEOS = {
    # 🌐 Web Dev
    "JavaScript": "https://www.youtube.com/embed/W6NZfCO5SIk",
    "HTML": "https://www.youtube.com/embed/UB1O30fR-EE",
    "CSS": "https://www.youtube.com/embed/yfoY53QXEnI",
    "React": "https://www.youtube.com/embed/Tn6-PIqc4UM",

    # ☕ Java
    "Java Basics": "https://www.youtube.com/embed/eIrMbAQSU34",
    "Java Inheritance": "https://www.youtube.com/embed/3x0u7g3H0uI",
    "JVM Memory": "https://www.youtube.com/embed/ZBJ0u9MaKtM",

    # 🐍 Python
    "Python Syntax": "https://www.youtube.com/embed/_uQrJ0TkZlc",
    "Data Structures": "https://www.youtube.com/embed/R-HLU9Fl5ug",
    "Python OOP": "https://www.youtube.com/embed/JeznW_7DlB0",

    # 🗄 SQL
    "SQL": "https://www.youtube.com/embed/7S_tz1z_5bA",
    "SQL Joins": "https://www.youtube.com/embed/9yeOJ0ZMUYw",
    "Database Basics": "https://www.youtube.com/embed/ztHopE5Wnpc"
}

def extract_skills_nlp(text):
    doc = nlp(text.lower())
    return set([token.text for token in doc if token.pos_ in ['NOUN', 'PROPN'] and not token.is_stop])

def generate_resume_feedback(text):
    text = text.lower()

    score = 50
    suggestions = []
    missing = []

    # Sections check
    if "project" in text:
        score += 10
    else:
        suggestions.append("Add Projects section")

    if "experience" in text:
        score += 10
    else:
        suggestions.append("Add Experience section")

    if "skills" in text:
        score += 10
    else:
        suggestions.append("Add Skills section")

    # Skills check
    tech_keywords = ["python", "java", "react", "sql", "api"]

    for skill in tech_keywords:
        if skill not in text:
            missing.append(skill)

    # Action words
    if "developed" in text or "built" in text:
        score += 10
    else:
        suggestions.append("Use action verbs like Developed, Built")

    return score, missing, suggestions

# @csrf_exempt
# def chatbot_response(request):

#     if request.method == "POST":

#         # =========================
#         # 📄 RESUME UPLOAD PART
#         # =========================
#         if request.FILES.get('resume'):

#             user_id = request.session.get('user_id')
#             user = User.objects.get(id=user_id)

#             resume = request.FILES['resume']
#             user.resume_file.save(resume.name, resume)

#             text = extract_resume_text(user.resume_file.path)
#             score, missing, suggestions = generate_resume_feedback(text)
#             extracted_skills = extract_skills_from_text(text)

#            # SAVE SKILLS IN DB (FIXED VERSION)
#             User_Skills.objects.filter(user=user).delete()

#             for skill in extracted_skills:

#                 if isinstance(skill, str):
#                     skill_name = skill.lower()
#                 else:
#                     skill_name = skill.skill_name.lower()

#                 skill_obj, _ = Skills.objects.get_or_create(
#                     skill_name=skill_name
#                 )

#                 User_Skills.objects.get_or_create(
#                     user=user,
#                     skill=skill_obj
#                 )

#             # 🔥 ROLE MATCHING
#             user_skills = set([
#                     s.lower() if isinstance(s, str) else s.skill_name.lower()
#                     for s in extracted_skills
#                 ])

#             best_role = None
#             best_match = 0
#             missing_skills = []

#             for role in Job_Roles.objects.all():

#                 role_skills = Job_Role_Skills.objects.filter(job_role=role)
#                 role_skill_list = set([r.skill.skill_name.lower() for r in role_skills])

#                 matched = user_skills & role_skill_list
#                 missing = role_skill_list - user_skills

#                 match_percent = int((len(matched)/len(role_skill_list))*100) if role_skill_list else 0

#                 if match_percent > best_match:
#                     best_match = match_percent
#                     best_role = role
#                     missing_skills = list(missing)

#             # Save in session
#             request.session['target_role'] = best_role.role_name
#             request.session['missing_skills'] = missing_skills
#             request.session['base_score'] = best_match

#             return JsonResponse({
#                 "reply": f"""
#                 📄 <b>Resume Score:</b> {score}%<br><br>

#                 ❌ <b>Missing Skills:</b><br>
#                 {'<br>'.join(missing)}<br><br>

#                 ⚠ <b>Improvements:</b><br>
#                 {'<br>'.join(suggestions)}<br><br>

#                 🎯 <b>Best Role:</b> {best_role.role_name}<br>
#                 📊 Match Score: <b>{best_match}%</b><br><br>

#                 <button class='start-test-btn' onclick="sendMCQResponse('START_TEST')">
#                 🚀 Start Skill Test
#                 </button>
#                 """
#             })

#         # =========================
#         # 🧠 CHAT / TEST FLOW
#         # =========================
#         msg = request.POST.get("message")

#         # START TEST
#         if msg == "START_TEST":

#             role = request.session.get("target_role", "Web Developer")

#             request.session['quiz'] = QUESTION_MASTER.get(role, QUESTION_MASTER['Web Developer'])
#             request.session['q_index'] = 0
#             request.session['score'] = 0
#             request.session['weak_topics'] = []

#             return send_question(request)

#         # ANSWER FLOW
#         if 'q_index' in request.session:

#             quiz = request.session['quiz']
#             idx = request.session['q_index']

#             if msg == quiz[idx]['ans']:
#                 request.session['score'] += 1
#             else:
#                 request.session['weak_topics'].append(quiz[idx]['topic'])

#             request.session['q_index'] += 1

#             if request.session['q_index'] < len(quiz):
#                 return send_question(request)

#             else:
#                 # FINAL RESULT
#                 score = request.session['score']
#                 base = request.session.get('base_score', 0)

#                 final_score = int((base + (score * 10)) / 2)

#                 weak = set(request.session['weak_topics'])

#                 missing = request.session.get('missing_skills', [])

#                 reply = f"<h2>🏁 Final Score: {final_score}%</h2>"

#                 reply += "<h3>📌 Improve Skills:</h3><ul>"

#                 for skill in missing:
#                     reply += f"<li style='color:red;'>Add Skill: {skill}</li>"

#                 for topic in weak:
#                     reply += f"<li style='color:orange;'>Study: {topic}</li>"

#                 reply += "</ul>"

#                 # 🎥 VIDEO EMBED START

#                 video_links = ""

#                 for topic in weak:
#                     topic = topic.strip()
#                     if topic in TOPIC_VIDEOS:
#                         video_links += f"""
#                         <div style="margin-top:10px;">
#                         <b>🎥 {topic}</b><br>
#                         <iframe width="100%" height="200"
#                         src="{TOPIC_VIDEOS[topic]}"
#                         frameborder="0"
#                         allowfullscreen>
#                         </iframe>
#                         </div>
#                         """

#                 reply += "<h3>🎥 Recommended Learning:</h3>"
#                 reply += video_links


#             if msg.lower().strip() in ["thank you", "thanks"]:
#                 return JsonResponse({"reply": "🤖 You're welcome! Have a good day 😄"})

#     return JsonResponse({"reply": "Invalid Request"})

@csrf_exempt
def chatbot_response(request):
    if request.method != "POST":
        return JsonResponse({"reply": "Invalid Request"})

    msg = request.POST.get("message", "").strip()

    # =========================
    # 📄 RESUME UPLOAD PART
    # =========================
    if request.FILES.get('resume'):
        user_id = request.session.get('user_id')
        if not user_id:
            return JsonResponse({"reply": "⚠ Please login first."})

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return JsonResponse({"reply": "⚠ User not found."})

        resume = request.FILES['resume']
        user.resume_file.save(resume.name, resume)

        text = extract_resume_text(user.resume_file.path)
        score, missing, suggestions = generate_resume_feedback(text)
        extracted_skills = extract_skills_from_text(text)

        # SAVE SKILLS IN DB
        User_Skills.objects.filter(user=user).delete()
        for skill in extracted_skills:
            skill_name = skill.lower() if isinstance(skill, str) else skill.skill_name.lower()
            skill_obj, _ = Skills.objects.get_or_create(skill_name=skill_name)
            User_Skills.objects.get_or_create(user=user, skill=skill_obj)

        # 🔥 ROLE MATCHING
        user_skills = set([s.lower() if isinstance(s, str) else s.skill_name.lower() for s in extracted_skills])
        best_role = None
        best_match = 0
        missing_skills = []

        for role in Job_Roles.objects.all():
            role_skills = Job_Role_Skills.objects.filter(job_role=role)
            role_skill_list = set([r.skill.skill_name.lower() for r in role_skills])

            if not role_skill_list:
                continue

            matched = user_skills & role_skill_list
            missing = role_skill_list - user_skills
            match_percent = int((len(matched)/len(role_skill_list))*100)

            if match_percent > best_match:
                best_match = match_percent
                best_role = role
                missing_skills = list(missing)

        # ✅ HANDLE None best_role
        role_name = best_role.role_name if best_role else "Unknown Role"
        request.session['target_role'] = role_name
        request.session['missing_skills'] = missing_skills
        request.session['base_score'] = best_match

        return JsonResponse({
            "reply": f"""
            📄 <b>Resume Score:</b> {score}%<br><br>
            ❌ <b>Missing Skills:</b><br>{'<br>'.join(missing)}<br><br>
            ⚠ <b>Improvements:</b><br>{'<br>'.join(suggestions)}<br><br>
            🎯 <b>Best Role:</b> {role_name}<br>
            📊 Match Score: <b>{best_match}%</b><br><br>
            <button class='start-test-btn' onclick="sendMCQResponse('START_TEST')">
            🚀 Start Skill Test
            </button>
            """
        })

    # =========================
    # 🧠 CHAT / TEST FLOW
    # =========================
    # START TEST
    if msg == "START_TEST":
        role = request.session.get("target_role", "Web Developer")
        request.session['quiz'] = QUESTION_MASTER.get(role, QUESTION_MASTER['Web Developer'])
        request.session['q_index'] = 0
        request.session['score'] = 0
        request.session['weak_topics'] = []

        return send_question(request)

    # ANSWER FLOW
    if 'q_index' in request.session:
        quiz = request.session.get('quiz', [])
        idx = request.session.get('q_index', 0)

        # ✅ SAFETY CHECK: quiz empty or idx out of range
        if not quiz or idx >= len(quiz):
            return JsonResponse({"reply": "⚠ Quiz finished or no questions available."})

        # ✅ CHECK ANSWER
        if msg == quiz[idx].get('ans'):
            request.session['score'] += 1
        else:
            request.session['weak_topics'].append(quiz[idx].get('topic', 'Unknown'))

        request.session['q_index'] += 1

        # NEXT QUESTION OR FINAL RESULT
        if request.session['q_index'] < len(quiz):
            return send_question(request)

        # FINAL RESULT
        score = request.session.get('score', 0)
        base = request.session.get('base_score', 0)
        final_score = int((base + (score * 10)) / 2)
        weak = set(request.session.get('weak_topics', []))
        missing = request.session.get('missing_skills', [])

        reply = f"<h2>🏁 Final Score: {final_score}%</h2>"
        reply += "<h3>📌 Improve Skills:</h3><ul>"
        for skill in missing:
            reply += f"<li style='color:red;'>Add Skill: {skill}</li>"
        for topic in weak:
            reply += f"<li style='color:orange;'>Study: {topic}</li>"
        reply += "</ul>"

        # 🎥 VIDEO EMBED
        video_links = ""
        for topic in weak:
            if topic.strip() in TOPIC_VIDEOS:
                video_links += f"""
                <div style="margin-top:10px;">
                <b>🎥 {topic.strip()}</b><br>
                <iframe width="100%" height="200" src="{TOPIC_VIDEOS[topic.strip()]}" frameborder="0" allowfullscreen></iframe>
                </div>
                """
        reply += "<h3>🎥 Recommended Learning:</h3>" + video_links

        if msg.lower().strip() in ["thank you", "thanks"]:
            return JsonResponse({"reply": "🤖 You're welcome! Have a good day 😄"})

        return JsonResponse({"reply": reply})

    return JsonResponse({"reply": "Invalid Request"})

def chatbot_page(request):

    user_id = request.session.get('user_id')

    if not user_id:
        return redirect('/login')   # 🔐 बिना login access नाही

    return render(request, "chatbot.html")

def send_question(request):
    quiz = request.session['quiz']
    idx = request.session['q_index']
    q = quiz[idx]

    # Question text
    html = f"<div style='margin-bottom: 15px;'><b>Q{idx+1}:</b> {q['q']}</div>"

    # 🔹 Options vertically aligned
    for opt in q['options']:
        html += f"""
        <div style='margin-bottom:10px;'>
            <button 
                class='mcq-btn'
                style='width:100%; padding:12px; border-radius:10px; border:1px solid #6366f1; background:#ffffff; cursor:pointer; font-weight:500; text-align:left;'
                onclick="sendMCQResponse('{opt}')"
            >
            {opt}
            </button>
        </div>
        """

    return JsonResponse({"reply": html})