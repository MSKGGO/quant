# Quant 프로젝트 — Claude Code 컨텍스트

## 프로젝트 개요

S&P500, KOSPI에 대해 **바이앤홀드 vs 섀넌의 도깨비** 전략 성과를 비교·분석하는 퀀트 리서치 프로젝트.

## 완료된 작업

- `shannon_demon_strategy.py` — 핵심 전략 구현 및 차트 생성 스크립트
  - 바이앤홀드: 초기 전액 매수 후 보유
  - 섀넌의 도깨비: 주식 70% / 현금 30%, **격주 금요일** 리밸런싱
  - 성과 지표: 총수익률, CAGR, 연간 변동성, 샤프지수, MDD
  - 차트: 누적수익률 / 초과성과 / 낙폭(Drawdown) 3단 패널
  - 데이터 소스 우선순위: yfinance → 로컬 CSV → GBM 합성 데이터

- `requirements.txt` — 의존성 목록

## 즉시 해야 할 작업

이전 환경(원격 샌드박스)은 인터넷이 차단되어 yfinance로 실제 데이터를 가져오지 못하고
GBM 합성 데이터로 시뮬레이션했다. **이 로컬 환경에서는 인터넷이 되므로 아래를 실행하라.**

```bash
pip install -r requirements.txt
python shannon_demon_strategy.py
```

실행하면 자동으로 Yahoo Finance에서 `^GSPC`(S&P500), `^KS11`(KOSPI) 실제 데이터를 받아
`strategy_comparison.png` 차트를 생성한다.

## 파일 구조

```
quant/
├── CLAUDE.md                   # 이 파일 (프로젝트 컨텍스트)
├── shannon_demon_strategy.py   # 메인 전략 비교 스크립트
├── requirements.txt            # pip 의존성
├── strategy_comparison.png     # 생성된 차트 (GBM 데이터 기준)
└── data/                       # (선택) 로컬 CSV 데이터
    ├── SP500.csv               # 열: Date, Close
    └── KOSPI.csv               # 열: Date, Close
```

## 전략 파라미터 (shannon_demon_strategy.py 상단에서 수정 가능)

| 파라미터 | 현재값 | 설명 |
|----------|--------|------|
| `START_DATE` | `2020-01-01` | 백테스트 시작일 |
| `STOCK_RATIO` | `0.70` | 섀넌 전략 주식 비중 |
| `CASH_RATIO` | `0.30` | 섀넌 전략 현금 비중 |
| `REBAL_WEEKS` | `2` | 리밸런싱 주기 (주) |

## 추가 분석 아이디어 (다음 작업 후보)

- 리밸런싱 주기별(주간/격주/월간) 성과 비교
- 주식 비중별(50/50, 60/40, 70/30, 80/20) 민감도 분석
- 거래 비용(슬리피지, 세금) 반영
- 코스피200, 나스닥100 등 다른 지수 추가
- 섀넌의 도깨비 vs 정적 자산배분(60/40) 비교
