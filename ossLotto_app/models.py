from django.db import models
from django.contrib.auth.models import User


class LottoResult(models.Model):
    """
    각 회차의 당첨 번호 정보
    """
    draw_number = models.IntegerField(unique=True)  # 회차 번호
    winning_numbers = models.JSONField()            # 예: [3, 12, 15, 21, 34, 40]
    bonus_number = models.IntegerField()            # 보너스 번호
    draw_date = models.DateTimeField(auto_now_add=True)
    is_finalized = models.BooleanField(default=False)  # 확정 여부 (True 시 수정 불가)

    def __str__(self):
        return f"{self.draw_number}회차 당첨결과"


class LottoTicket(models.Model):
    """
    사용자가 구입한 로또 티켓 (자동 / 수동)
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    numbers = models.JSONField()  # 6개의 번호가 들어있는 리스트 >> [1, 2, 3, 4, 5, 6]
    draw_number = models.IntegerField(null=True, blank=True)  # 해당 회차
    is_auto = models.BooleanField(default=False)               # 자동 생성 여부
    created_at = models.DateTimeField(auto_now_add=True)

    # 결과 필드
    is_winner = models.BooleanField(default=False)
    matched_count = models.IntegerField(default=0)
    bonus_matched = models.BooleanField(default=False)
    prize_amount = models.BigIntegerField(default=0)

    def __str__(self):
        return f"{self.user.username}님의 {self.draw_number or '미정'}회차 티켓"

    def check_result(self, result: 'LottoResult'):
        """
        당첨 번호와 비교하여 결과 계산
        """
        user_nums = set(self.numbers)
        win_nums = set(result.winning_numbers)

        matched = len(user_nums & win_nums)
        bonus_hit = result.bonus_number in user_nums

        self.matched_count = matched
        self.bonus_matched = bonus_hit

        # 기본 로또 규칙
        if matched == 6:
            rank, prize = 1, 2000000000
        elif matched == 5 and bonus_hit:
            rank, prize = 2, 50000000
        elif matched == 5:
            rank, prize = 3, 1000000
        elif matched == 4:
            rank, prize = 4, 50000
        elif matched == 3:
            rank, prize = 5, 5000
        else:
            rank, prize = None, 0

        self.is_winner = rank is not None
        self.prize_amount = prize
        self.save()
        return rank, prize


class WinnerPayment(models.Model):
    ticket = models.ForeignKey(LottoTicket, on_delete=models.CASCADE)
    amount = models.PositiveIntegerField(default=0)  # ✅ 지급 금액 추가
    paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.ticket.user.username} - {self.amount}원"

