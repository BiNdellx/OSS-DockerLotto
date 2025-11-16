from django.contrib import admin
from django.urls import path
from django.template.response import TemplateResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count
import random
from datetime import datetime

from .models import LottoResult, LottoTicket, WinnerPayment

# -----------------------------
# 🔹 기존 모델 admin 등록 해제
# -----------------------------
for model in [LottoResult, LottoTicket, WinnerPayment]:
    try:
        admin.site.unregister(model)
    except admin.sites.NotRegistered:
        pass


# -----------------------------
# 🔹 관리자 대시보드 (/admin/)
# -----------------------------
@staff_member_required
def admin_dashboard_view(request):
    context = {
        "user": request.user,
    }
    return TemplateResponse(request, "admin/admin_home.html", context)


# -----------------------------
# 🔹 판매 실적 (/admin/sales/)
# -----------------------------
@staff_member_required
def admin_sales_view(request):
    sales = (
        LottoTicket.objects
        .values('draw_number')
        .annotate(
            ticket_count=Count('id'),
            user_count=Count('user', distinct=True)
        )
        .order_by('-draw_number')
    )
    for s in sales:
        s['total_amount'] = s['ticket_count'] * 5000

    context = {
        "user": request.user,
        "sales": sales,
    }
    return TemplateResponse(request, "admin/admin_sales.html", context)


# -----------------------------
# 🔹 로또 추첨 (/admin/draw/)
# -----------------------------
from django.shortcuts import redirect, get_object_or_404

@staff_member_required
def admin_draw_view(request):
    error = None
    next_draw_number = None

    if request.method == "POST":
        action = request.POST.get("action")

        latest_draw = LottoResult.objects.order_by('-draw_number').first()
        next_draw_number = latest_draw.draw_number + 1 if latest_draw else 1

        # ✅ 자동 추첨
        if action == "auto":
            winning_numbers = sorted(random.sample(range(1, 46), 6))
            bonus_number = random.choice([x for x in range(1, 46) if x not in winning_numbers])

            LottoResult.objects.create(
                draw_number=next_draw_number,
                winning_numbers=winning_numbers,
                bonus_number=bonus_number,
                draw_date=datetime.now()
            )

            # 결과 페이지로 이동
            return redirect(f"/admin/draw/result/{next_draw_number}/")

        # ✅ 수동 추첨
        elif action == "manual":
            try:
                nums = [int(request.POST.get(f"num{i}")) for i in range(1, 7)]
                bonus = int(request.POST.get("bonus"))

                if any(n < 1 or n > 45 for n in nums + [bonus]):
                    error = "모든 번호는 1~45 사이여야 합니다."
                elif len(set(nums)) != 6:
                    error = "중복되지 않는 6개의 번호를 입력하세요."
                elif bonus in nums:
                    error = "보너스 번호는 일반 번호와 달라야 합니다."
                else:
                    LottoResult.objects.create(
                        draw_number=next_draw_number,
                        winning_numbers=sorted(nums),
                        bonus_number=bonus,
                        draw_date=datetime.now()
                    )

                    # ✅ 수동도 동일하게 결과 페이지로 리디렉션
                    return redirect(f"/admin/draw/result/{next_draw_number}/")
            except (TypeError, ValueError):
                error = "올바른 숫자를 입력하세요."

    context = {
        "user": request.user,
        "error": error,
    }
    return TemplateResponse(request, "admin/admin_draw.html", context)


# ✅ 새 회차 결과 확인 페이지
@staff_member_required
def admin_draw_result_view(request, draw_number):
    result = get_object_or_404(LottoResult, draw_number=draw_number)
    context = {
        "user": request.user,
        "result": result,
    }
    return TemplateResponse(request, "admin/admin_draw_result.html", context)




# -----------------------------
# 🔹 당첨자 현황 (/admin/winners/)
# -----------------------------
@staff_member_required
def admin_winners_view(request):
    # 로또 결과가 존재하는 회차 목록
    draw_numbers = (
        LottoResult.objects
        .values_list('draw_number', flat=True)
        .order_by('-draw_number')
    )

    context = {
        "user": request.user,
        "draw_numbers": draw_numbers,
    }
    return TemplateResponse(request, "admin/admin_winners_list.html", context)

@staff_member_required
def admin_winner_detail_view(request, draw_number):
    result = get_object_or_404(LottoResult, draw_number=draw_number)

    # 해당 회차 티켓들
    tickets = LottoTicket.objects.filter(draw_number=draw_number)

    winners = []

    for ticket in tickets:
        rank, prize = ticket.check_result(result)
        if rank:  # 당첨자일 때만
            winners.append({
                "rank": rank,
                "user": ticket.user.username,
                "numbers": ticket.numbers,
                "matched": ticket.matched_count,
                "bonus": ticket.bonus_matched,
                "prize": prize,
            })

    # 등수 오름차순 정렬 (1등 → 5등)
    winners = sorted(winners, key=lambda x: x['rank'])

    # 통계
    stats = {}
    for w in winners:
        stats[w["rank"]] = stats.get(w["rank"], 0) + 1

    context = {
        "user": request.user,
        "draw_number": draw_number,
        "result": result,
        "winners": winners,
        "stats": stats,
        "total": len(winners),
    }
    return TemplateResponse(request, "admin/admin_winner_detail.html", context)


# -----------------------------
# 🔹 admin URL 재정의
# -----------------------------
def get_admin_urls(urls):
    custom_urls = [
        path("", admin_dashboard_view, name="custom_admin_dashboard"),
        path("sales/", admin_sales_view, name="custom_admin_sales"),
        path("draw/", admin_draw_view, name="custom_admin_draw"),
        path("draw/result/<int:draw_number>/", admin_draw_result_view, name="custom_admin_draw_result"),
        path("winners/", admin_winners_view, name="custom_admin_winners"),
        path("winners/<int:draw_number>/", admin_winner_detail_view, name="custom_admin_winner_detail"),
    ]
    return custom_urls + urls


# 재귀 방지 안전 오버라이드
original_get_urls = admin.site.get_urls
admin.site.get_urls = lambda: get_admin_urls(original_get_urls())
