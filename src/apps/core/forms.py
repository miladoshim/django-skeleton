from django import forms

from apps.core.services.arcaptcha_service import ARCaptchaService

# class NewsletterSubscriberForm(forms.ModelForm):
#     email = forms.EmailField(
#         widget=forms.EmailInput(
#             attrs={
#                 "class": "form-control",
#             },
#         ),
#     )

#     class Meta:
#         model = NewsletterSubscriber
#         fields = ["email"]


class CaptchaForm(forms.Form):
    captcha_token = forms.CharField(widget=forms.HiddenInput(), required=False)

    def clean(self):
        cleaned_data = super().clean()

        if not ARCaptchaService.verify(cleaned_data.get("captcha_token", "")):
            raise forms.ValidationError("کد امنیتی را تایید کنید")

        return cleaned_data


class SearchForm(forms.Form):
    query = forms.CharField(min_length=3, max_length=150, required=True, label="جستجو")


class ContactForm(forms.Form):
    name = forms.CharField(
        min_length=3,
        max_length=128,
        required=True,
        widget=forms.TextInput(
            attrs={"class": "form-control"},
        ),
    )
    phone = forms.CharField(
        max_length=11,
        required=True,
        error_messages={"required": "شماره موبایل الزامی می باشد."},
    )
    message = forms.CharField(
        max_length=1024,
        required=True,
        widget=forms.Textarea(
            attrs={"class": "form-control"},
        ),
    )




class CommentCreateForm(forms.Form):
    comment = forms.CharField(
        label="دیدگاه",
        max_length=1024,
        min_length=3,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "دیدگاه خود را بنویسید...",
            }
        ),
        error_messages={
            "required": "متن دیدگاه الزامی است.",
            "min_length": "دیدگاه باید حداقل ۳ کاراکتر باشد.",
            "max_length": "دیدگاه نمی‌تواند بیش از ۱۰۲۴ کاراکتر باشد.",
        },
    )
    parent_id = forms.IntegerField(required=False, widget=forms.HiddenInput)

    def clean_comment(self):
        text = self.cleaned_data["comment"].strip()
        if len(text) < 3:
            raise forms.ValidationError("دیدگاه بسیار کوتاه است.")
        return text


class CommentReplyCreateForm(forms.Form):
    reply = forms.CharField(
        min_length=4,
        max_length=1024,
        required=True,
        label="متن پاسخ",
        widget=forms.Textarea(
            attrs={"class": "form-control"},
        ),
    )
    pid = forms.HiddenInput()