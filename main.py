# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
from datetime import date
from decimal import Decimal, InvalidOperation

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        정규화값 = 원값.strip()
        try:
            if 정규화값.endswith("분"):
                값 = int(정규화값[:-1].strip())
            elif 정규화값.endswith("시간"):
                값 = int(Decimal(정규화값[:-2].strip()) * 60)
            else:
                값 = int(정규화값)
        except (InvalidOperation, ValueError, OverflowError):
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def _분류별_집계(남김):
    """분류별 합계, 건수, 최댓값을 계산한다."""
    집계 = {}
    for _, 분류, 값 in 남김:
        if 분류 not in 집계:
            집계[분류] = {"합계": 값, "건수": 1, "최댓값": 값}
            continue

        집계[분류]["합계"] += 값
        집계[분류]["건수"] += 1
        if 값 > 집계[분류]["최댓값"]:
            집계[분류]["최댓값"] = 값

    return 집계


def _기간별_합계(남김, 기준):
    """정제된 기록을 ISO 주차 또는 월별 합계로 묶는다."""
    합계 = {}
    for 날짜, _, 값 in 남김:
        날짜값 = date.fromisoformat(날짜)
        if 기준 == "주별":
            주차 = 날짜값.isocalendar()
            기간 = f"{주차.year}-W{주차.week:02d}"
        elif 기준 == "월별":
            기간 = f"{날짜값.year}-{날짜값.month:02d}"
        else:
            raise ValueError("기준은 '주별' 또는 '월별'이어야 합니다.")

        합계[기간] = 합계.get(기간, 0) + 값

    return 합계


def 결과_내보내기(남김, 설정, 경로="분석결과.csv"):
    """분류·기간별 집계와 전체 평균을 CSV 파일로 저장한다."""
    단위 = 설정["단위"]
    집계 = _분류별_집계(남김)

    with open(경로, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["구분", "기간", "분류", "합계", "건수", "최댓값", "평균", "단위"])

        for 분류 in sorted(집계, key=lambda k: -집계[k]["합계"]):
            writer.writerow([
                "분류별", "", 분류,
                집계[분류]["합계"], 집계[분류]["건수"],
                집계[분류]["최댓값"], "", 단위,
            ])

        for 기준 in ("주별", "월별"):
            기간합계 = _기간별_합계(남김, 기준)
            for 기간 in sorted(기간합계):
                writer.writerow([기준, 기간, "", 기간합계[기간], "", "", "", 단위])

        if 남김:
            평균 = sum(값 for _, _, 값 in 남김) / len(남김)
            writer.writerow(["전체 평균", "", "", "", "", "", "%.1f" % 평균, 단위])
        else:
            writer.writerow(["전체 평균", "", "", "", "", "", "", 단위])


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    집계 = _분류별_집계(남김)

    print()
    print("[분류별 합계]")
    for 분류 in sorted(집계, key=lambda k: -집계[k]["합계"]):
        print("  %-12s %10s %s" % (
            분류, format(집계[분류]["합계"], ","), 단위))

    print()
    print("[분류별 건수]")
    for 분류 in sorted(집계, key=lambda k: -집계[k]["건수"]):
        print("  %-12s %10s 건" % (
            분류, format(집계[분류]["건수"], ",")))

    print()
    print("[분류별 최댓값]")
    for 분류 in sorted(집계, key=lambda k: -집계[k]["최댓값"]):
        print("  %-12s %10s %s" % (
            분류, format(집계[분류]["최댓값"], ","), 단위))

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")

    for 기준 in ("주별", "월별"):
        기간합계 = _기간별_합계(남김, 기준)
        print()
        print("[%s 합계]" % 기준)
        if 기간합계:
            for 기간 in sorted(기간합계):
                print("  %-12s %10s %s" % (
                    기간, format(기간합계[기간], ","), 단위))
        else:
            print("  분석할 행이 없습니다")


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    결과_경로 = "분석결과.csv"
    결과_내보내기(남김, 설정, 결과_경로)
    print("분석 결과를 %s에 저장했습니다." % 결과_경로)


if __name__ == "__main__":
    main()
