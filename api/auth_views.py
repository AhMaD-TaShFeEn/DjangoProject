from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import login
from django.shortcuts import render, redirect

def login_view(request):
    if request.user.is_authenticated:
        return redirect("/")

    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect(request.GET.get("next") or "/")

    context = {
        "form": form,
        "show_demo_creds": True, 
        "demo_username": "admin",
        "demo_password": "admin@123",
    }

    return render(request, "api/login.html", context)

def logout_view(request):
    logout(request)
    return redirect("/login/")
