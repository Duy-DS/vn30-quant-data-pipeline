import numpy as np
import pandas as pd
from scipy.optimize import minimize

def calculate_optimal_portfolio(df_wide: pd.DataFrame, risk_free_rate: float = 0.02):
    """
    Calculates the optimal portfolio weights using Markowitz Portfolio Optimization.
    
    Args:
        df_wide (pd.DataFrame): DataFrame with Date index and Ticker columns (Close prices).
        risk_free_rate (float): Annual risk-free rate (default 2%).
        
    Returns:
        dict: Contains optimal weights, expected return, volatility, and Sharpe ratio.
    """
    # 1. Calculate Daily Returns
    returns = df_wide.pct_change().dropna()
    
    # 2. Annualized Average Returns and Covariance Matrix
    mean_daily_returns = returns.mean()
    cov_matrix = returns.cov()
    
    # Assume 252 trading days
    clean_returns = mean_daily_returns * 252
    clean_cov = cov_matrix * 252
    
    num_assets = len(df_wide.columns)
    tickers = df_wide.columns.tolist()
    
    # 3. Define Optimization Constraints & Objective
    def get_portfolio_metrics(weights, mean_returns, cov_matrix, risk_free_rate):
        weights = np.array(weights)
        portfolio_return = np.sum(mean_returns * weights)
        portfolio_volatility = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
        sharpe_ratio = (portfolio_return - risk_free_rate) / portfolio_volatility
        return np.array([portfolio_return, portfolio_volatility, sharpe_ratio])
    
    def negative_sharpe(weights, mean_returns, cov_matrix, risk_free_rate):
        return -get_portfolio_metrics(weights, mean_returns, cov_matrix, risk_free_rate)[2]
    
    # Constraints: Sum of weights = 1, 0 <= weight <= 1
    constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
    bounds = tuple((0.0, 1.0) for asset in range(num_assets))
    
    # Initial Guess (Equal weights)
    init_guess = num_assets * [1. / num_assets,]
    
    # 4. Perform Optimization
    result = minimize(negative_sharpe, init_guess, args=(clean_returns, clean_cov, risk_free_rate),
                      method='SLSQP', bounds=bounds, constraints=constraints)
    
    optimal_weights = result.x
    
    # 5. Calculate Final Metrics
    final_metrics = get_portfolio_metrics(optimal_weights, clean_returns, clean_cov, risk_free_rate)
    
    return {
        "status": "Success",
        "optimal_weights": dict(zip(tickers, np.round(optimal_weights, 4))),
        "expected_annual_return": round(final_metrics[0], 4),
        "annual_volatility": round(final_metrics[1], 4),
        "sharpe_ratio": round(final_metrics[2], 4)
    }
