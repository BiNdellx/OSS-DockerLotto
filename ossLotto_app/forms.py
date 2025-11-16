from django import forms

class ManualLottoForm(forms.Form):
    number1 = forms.IntegerField(min_value=1, max_value=45, label='번호 1')
    number2 = forms.IntegerField(min_value=1, max_value=45, label='번호 2')
    number3 = forms.IntegerField(min_value=1, max_value=45, label='번호 3')
    number4 = forms.IntegerField(min_value=1, max_value=45, label='번호 4')
    number5 = forms.IntegerField(min_value=1, max_value=45, label='번호 5')
    number6 = forms.IntegerField(min_value=1, max_value=45, label='번호 6')

    def clean(self):
        cleaned_data = super().clean()
        numbers = [
            cleaned_data.get('number1'),
            cleaned_data.get('number2'),
            cleaned_data.get('number3'),
            cleaned_data.get('number4'),
            cleaned_data.get('number5'),
            cleaned_data.get('number6'),
        ]

        # 값이 하나라도 None이면 (입력이 비어있으면) 에러
        if any(n is None for n in numbers):
            raise forms.ValidationError("모든 번호를 입력해주세요.")

        # 중복 체크
        if len(set(numbers)) != 6:
            raise forms.ValidationError("중복된 번호가 있습니다.")

        # 정렬된 리스트를 cleaned_data에 추가
        cleaned_data['numbers'] = sorted(numbers)
        return cleaned_data
