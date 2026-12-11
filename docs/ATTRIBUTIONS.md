# Data, Academic, Library & Tool Attributions

Meridian strictly uses public market data, open academic research datasets, and open-source software libraries. No proprietary, private, or brokerage account data is used.

---

## 1. Public & Academic Datasets

| Dataset | Source & License / Usage Basis | Exact Date Range | Bundled File & Verification |
| :--- | :--- | :--- | :--- |
| **Multi-Asset ETF Daily Adjusted Close (`SPY, QQQ, EFA, IEF, TLT, GLD, VNQ, DBC, SHY`)** | Yahoo Finance v8 public historical chart endpoint (dividend- and split-adjusted close; non-commercial educational research demonstration) | `2006-03-01` → `2026-12-10` (5,229 trading days) | `data/processed/market_prices.csv` (SHA-256 verified in `dataset_manifest.json`) |
| **U.S. 13-Week Treasury Bill Index (`^IRX`)** | Yahoo Finance v8 public historical chart endpoint (bridges trailing risk-free rate months after latest Kenneth French release) | `2006-03-01` → `2026-12-10` (5,226 trading days) | `data/processed/macro_rates.csv` |
| **Fama/French 5 Factors (2x3) Daily (`Mkt-RF, SMB, HML, RMW, CMA, RF`)** | Kenneth R. French Data Library, Tuck School of Business at Dartmouth (`mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html`; public academic research distribution) | `2006-03-01` → `2026-10-30` (5,201 trading days) | `data/processed/fama_french_5_factors.csv` |
| **10 Industry Portfolios Daily (Value-Weighted CRSP)** | Kenneth R. French Data Library, Tuck School of Business at Dartmouth (CRSP survivorship-bias-free sector portfolios) | `2006-03-01` → `2026-10-30` (5,201 trading days) | `data/processed/kf_10_industry_prices.csv` |
| **Synthetic Zero-Alpha 3-Regime Market** | Generated deterministically by `backend/meridian/data/synthetic.py` (original MIT-licensed code) | 3,024–3,780 synthetic business days (seeded) | Generated dynamically on demand |

---

## 2. Academic Literature & Quantitative Foundations

1. **Bailey, D. H., & López de Prado, M. (2014).** *The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality.* Journal of Portfolio Management, 40(5), 94–107.
2. **Bailey, D. H., Borwein, J. M., López de Prado, M., & Zhu, Q. J. (2015).** *The Probability of Backtest Overfitting.* Journal of Computational Finance, 20(4), 39–69.
3. **López de Prado, M. (2016).** *Building Diversified Portfolios that Outperform Out-of-Sample.* Journal of Portfolio Management, 42(4), 59–69. *(Hierarchical Risk Parity)*
4. **López de Prado, M. (2018).** *Advances in Financial Machine Learning.* Wiley. *(Purged & embargoed validation, anti-leakage practices)*
5. **DeMiguel, V., Garlappi, L., & Uppal, R. (2009).** *Optimal Versus Naive Diversification: How Inefficient is the 1/N Portfolio Strategy?* Review of Financial Studies, 22(5), 1915–1953.
6. **Ledoit, O., & Wolf, M. (2004).** *A Well-Conditioned Estimator for Large-Dimensional Covariance Matrices.* Journal of Multivariate Analysis, 88(2), 365–411.
7. **Black, F., & Litterman, R. (1992).** *Global Portfolio Optimization.* Financial Analysts Journal, 48(5), 28–43.
8. **Fama, E. F., & French, K. R. (2015).** *A Five-Factor Asset Pricing Model.* Journal of Financial Economics, 116(1), 1–22.
9. **Newey, W. K., & West, K. D. (1987).** *A Simple, Positive Semi-Definite, Heteroskedasticity and Autocorrelation Consistent Covariance Matrix.* Econometrica, 55(3), 703–708.
10. **Politis, D. N., & Romano, J. P. (1994).** *The Stationary Bootstrap.* Journal of the American Statistical Association, 89(428), 1303–1313.
11. **Vovk, V., Gammerman, A., & Shafer, G. (2005); Lei, J., et al. (2018).** *Distribution-Free Predictive Inference for Regression (Split Conformal Prediction).* Journal of the American Statistical Association, 113(523), 1094–1111.
12. **Rabiner, L. R. (1989).** *A Tutorial on Hidden Markov Models and Selected Applications in Speech Recognition.* Proceedings of the IEEE, 77(2), 257–286.

---

## 3. Software Libraries, Frameworks & Versions

### Backend & Quantitative Engine (Python 3.14)
- **NumPy** (`>=1.26.0`) — Vectorized numerical computation, log-space HMM EM, stationary bootstrap, CSCV.
- **SciPy** (`>=1.11.0`) — Hierarchical clustering (`linkage`, `leaves_list`), SLSQP simplex optimization, Normal & Student-$t$ distributions.
- **Pandas** (`>=2.1.0`) — Calendar alignment, resampling, rolling statistics.
- **scikit-learn** (`>=1.4.0`) — `LedoitWolf` shrinkage covariance estimator, L2-regularized `Ridge` regression.
- **FastAPI** (`>=0.110.0`), **Uvicorn** (`>=0.27.0`), **Pydantic** (`>=2.6.0`) — Typed REST API and single-command SPA host.
- **Matplotlib** (`>=3.8.0`) — High-DPI publication benchmark figures (`research/outputs/fig1–fig4.png`).
- **Requests** (`>=2.31.0`) — Public dataset snapshot acquisition and optional BYOK LLM integration.

### Frontend Web Workstation (Node.js 24 / TypeScript 5.6)
- **React** (`18.3.1`), **TypeScript** (`5.6.3`), **Vite** (`6.4.6`) — Type-safe SPA architecture and fast production build.
- **Tailwind CSS** (`3.4.16`) — Accessible light/dark editorial precision design system.
- **Recharts** (`2.15.0`) — Responsive interactive SVG financial time-series, area, bar, and fan charts.
- **Lucide React** (`0.469.0`) — Clean crisp monochrome iconography.
- **Google Fonts** — `Newsreader` (editorial serif), `Inter` (UI sans), `JetBrains Mono` (tabular numeric alignment).

### Brand & Visual Assets
- Custom original geometric SVG logo system (`brand/meridian-logo.svg`, `meridian-logo-light.svg`, `meridian-wordmark.svg`, `favicon.svg`, `social-card.svg`) created specifically for Meridian.
