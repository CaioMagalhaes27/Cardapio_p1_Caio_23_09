from django import forms


class PeriodoForm(forms.Form):
    inicio = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    fim = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )


def filtrar_periodo_pedidos(request, qs, campo_data='data_criacao'):
    form = PeriodoForm(request.GET)
    if form.is_valid():
        inicio = form.cleaned_data.get('inicio')
        fim = form.cleaned_data.get('fim')
        if inicio:
            qs = qs.filter(**{f'{campo_data}__date__gte': inicio})
        if fim:
            qs = qs.filter(**{f'{campo_data}__date__lte': fim})
    return qs, form