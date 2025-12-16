from django import forms
from decimal import Decimal


class OrdersSearchForm(forms.Form):
    start = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    state = forms.CharField(required=False)
    category = forms.CharField(required=False)
    status = forms.CharField(required=False)
    b2b = forms.ChoiceField(
        required=False,
        choices=[("", "Any"), ("true", "True"), ("false", "False")],
    )
    min_amount = forms.DecimalField(required=False, min_value=Decimal("0.00"))
    limit = forms.IntegerField(required=False, min_value=1, max_value=200, initial=50)
    offset = forms.IntegerField(required=False, min_value=0, initial=0)

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start")
        end = cleaned.get("end")
        if start and end and start > end:
            raise forms.ValidationError("Start date cannot be after end date.")
        return cleaned


class OrderDetailForm(forms.Form):
    order_id = forms.CharField(required=True)


class RevenueByCategoryForm(forms.Form):
    start = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    state = forms.CharField(required=False)
    top = forms.IntegerField(required=False, min_value=1, max_value=50, initial=10)

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start")
        end = cleaned.get("end")
        if start and end and start > end:
            raise forms.ValidationError("Start date cannot be after end date.")
        return cleaned


class CancellationRateForm(forms.Form):
    start = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    category = forms.CharField(required=False)
    top = forms.IntegerField(required=False, min_value=1, max_value=50, initial=10)

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start")
        end = cleaned.get("end")
        if start and end and start > end:
            raise forms.ValidationError("Start date cannot be after end date.")
        return cleaned


class OrderLineCreateForm(forms.Form):
    # Order fields
    order_id = forms.CharField(required=True)
    order_date = forms.DateField(required=True, widget=forms.DateInput(attrs={"type": "date"}))
    sales_channel = forms.CharField(required=True)
    fulfilment = forms.CharField(required=True)
    ship_service_level = forms.CharField(required=True)
    fulfilled_by = forms.CharField(required=False)
    is_b2b = forms.BooleanField(required=False)

    # Address
    city = forms.CharField(required=False)
    state = forms.CharField(required=False)
    postal_code = forms.CharField(required=False)
    country = forms.CharField(required=False)

    # Line
    status = forms.CharField(required=True)
    courier_status = forms.CharField(required=False)
    category = forms.CharField(required=False)
    size = forms.CharField(required=False)
    sku = forms.CharField(required=False)
    asin = forms.CharField(required=False)
    style = forms.CharField(required=False)
    qty = forms.IntegerField(required=True, min_value=0)
    currency = forms.CharField(required=False)
    amount = forms.DecimalField(required=False, min_value=Decimal("0.00"))
    promotion_ids_raw = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}))


class OrderLinePatchForm(forms.Form):
    line_id = forms.IntegerField(required=True, min_value=1)
    status = forms.CharField(required=False)
    courier_status = forms.CharField(required=False)
    qty = forms.IntegerField(required=False, min_value=0)
    currency = forms.CharField(required=False)
    amount = forms.DecimalField(required=False, min_value=Decimal("0.00"))


class OrderLineDeleteForm(forms.Form):
    line_id = forms.IntegerField(required=True, min_value=1)
    confirm = forms.BooleanField(required=True, label="I confirm deletion")
