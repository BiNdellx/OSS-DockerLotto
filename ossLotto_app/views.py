import json
import random
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.utils import timezone
from .models import LottoTicket, LottoResult, WinnerPayment
from .forms import ManualLottoForm

def signup(request):
    # ✅ 로그인 여부 상관없이 항상 회원가입 폼 보여주기
    # if request.user.is_authenticated:
    #     return redirect('mypage')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # 새로 만든 계정으로 세션 덮어씌움
            login(request, user)
            return redirect('mypage')
    else:
        form = UserCreationForm()

    return render(request, 'registration/signup.html', {'form': form})

@login_required
def buy_ticket(request):
    # 현재 회차 계산
    try:
        latest_result = LottoResult.objects.latest('draw_number')
        current_draw = latest_result.draw_number + 1
    except LottoResult.DoesNotExist:
        current_draw = 1

    if request.method == 'POST':
        form = ManualLottoForm(request.POST)
        if form.is_valid():
            # cleaned_data에서 번호 리스트 꺼내기
            numbers = form.cleaned_data.get('numbers')

            # LottoTicket 인스턴스 직접 생성
            ticket = LottoTicket.objects.create(
                user=request.user,
                draw_number=current_draw,
                numbers=numbers,
            )

            # 구매 완료 페이지 렌더링
            return render(request, 'ossLotto_app/buy_success.html', {
                'ticket': ticket,
                'current_draw': current_draw,
            })
    else:
        form = ManualLottoForm()

    return render(request, 'ossLotto_app/buy_ticket.html', {
        'form': form,
        'current_draw': current_draw,
    })

@login_required
def buy_success(request):
    return render(request, 'ossLotto_app/buy_success.html')

class CustomLoginView(LoginView):
    template_name = 'registration/login.html'

    def get_success_url(self):
        user = self.request.user
        # superuser는 Django admin 페이지로 이동
        if user.is_superuser:
            return '/admin/'
        # 일반 유저는 마이페이지로 이동
        return '/mypage/'
    
@login_required
def mypage(request):
    # superuser는 마이페이지 접근 차단
    if request.user.is_superuser or request.user.is_staff:
        return redirect('/admin/')
    
    return render(request, 'ossLotto_app/mypage.html')

@login_required
def check_result(request):
    results = LottoResult.objects.all().order_by('-draw_number')

    selected_draw = request.GET.get('draw')
    selected_result = None
    matched_tickets = []

    prize_table = {
        "1등": "2,000,000,000원",
        "2등": "70,000,000원",
        "3등": "1,500,000원",
        "4등": "50,000원",
        "5등": "5,000원",
        "꽝": "0원",
    }

    if selected_draw:
        try:
            selected_result = LottoResult.objects.get(draw_number=selected_draw)
            winning_nums = set(selected_result.winning_numbers)
            bonus = selected_result.bonus_number

            my_tickets = LottoTicket.objects.filter(
                user=request.user,
                draw_number=selected_draw
            )

            for ticket in my_tickets:
                user_nums = ticket.numbers
                user_set = set(user_nums)
                match_nums = sorted(list(winning_nums & user_set))
                match_count = len(match_nums)
                bonus_hit = bonus in user_set

                if match_count == 6:
                    rank = "1등"
                elif match_count == 5 and bonus_hit:
                    rank = "2등"
                elif match_count == 5:
                    rank = "3등"
                elif match_count == 4:
                    rank = "4등"
                elif match_count == 3:
                    rank = "5등"
                else:
                    rank = "꽝"

                matched_tickets.append({
                    'numbers': sorted(user_nums),
                    'matched': match_nums,
                    'rank': rank,
                    'prize': prize_table[rank]
                })

            # ✅ 당첨된 번호가 많은 순으로 정렬
            matched_tickets.sort(key=lambda t: len(t['matched']), reverse=True)

        except LottoResult.DoesNotExist:
            selected_result = None

    return render(request, 'ossLotto_app/check_result.html', {
        'results': results,
        'selected_result': selected_result,
        'matched_tickets': matched_tickets,
    })


def is_admin(user):
    return user.is_staff or user.is_superuser

@login_required
@csrf_exempt  # fetch로 JSON 전송 시 필요
def multi_buy(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            count = int(data.get('count', 0))
        except (ValueError, json.JSONDecodeError):
            return JsonResponse({'status': 'error', 'message': '잘못된 요청'})

        if count <= 0:
            return JsonResponse({'status': 'error', 'message': '장수는 1장 이상이어야 합니다.'})

        # ✅ 현재 회차 계산
        try:
            latest_result = LottoResult.objects.latest('draw_number')
            current_draw = latest_result.draw_number + 1
        except LottoResult.DoesNotExist:
            current_draw = 1

        # ✅ 요청한 장수만큼 랜덤 번호 생성 및 저장
        for _ in range(count):
            numbers = sorted(random.sample(range(1, 46), 6))
            LottoTicket.objects.create(
                user=request.user,
                draw_number=current_draw,
                numbers=numbers
            )

        return JsonResponse({'status': 'ok', 'count': count, 'draw': current_draw})
    return JsonResponse({'status': 'error', 'message': 'POST만 지원합니다.'})
