# 11/04 12:43 (Wed.)
# Code for a custom SocialAccountAdapter 
#   that auto-adds address_id and phone_number 
#   when the Google-OAuth auto-inserts a User record. 

from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from .models import Address

class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    def save_user(self, request, sociallogin, form=None):
        # 1. Check if this is a brand-new user from Google
        if not sociallogin.is_existing:
            
            # 2. Create a placeholder Address to satisfy the NOT NULL constraint
            # create if it doesn't already exist in the database
            placeholder_address, is_newly_created = Address.objects.get_or_create(
                address_line_1="Update your address",
                address_line_2="",
                city="Charlottesville",
                state="VA",
                zip="22904",
                country="USA"
            )
            
            # 3. Attach the required legacy fields BEFORE the database save
            sociallogin.user.address = placeholder_address
            sociallogin.user.phone_number = "000-000-0000"
            sociallogin.user.is_admin = False

        # 4. Let allauth handle the final user creation and linking
        user = super().save_user(request, sociallogin, form)
        return user