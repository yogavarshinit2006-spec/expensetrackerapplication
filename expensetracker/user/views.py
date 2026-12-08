from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import ProfileForm, RegistrationForm


def home(request):
    return render(request, "user/home.html")


@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("user:home")

    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Your account is ready. Welcome to Pocketwise!")
        return redirect("user:home")
    return render(request, "user/register.html", {"form": form})


@login_required
def profile(request):
    return render(request, "user/profile.html")


@login_required
@require_http_methods(["GET", "POST"])
def profile_edit(request):
    form = ProfileForm(
        request.POST if request.method == "POST" else None,
        instance=request.user,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile has been updated.")
        return redirect("user:profile")
    return render(request, "user/profile_edit.html", {"form": form})
