'''
Based on the belief that asset prices revert to their historical average, this
strategy is ideal for range-bound markets.
- Calculate a moving average (e.g., 20-day).
- Buy when the stock is significantly below the average.
- Sell when the stock is significantly above the average.
- Includes stop-loss and profit-booking levels for risk management.
'''


from backtesting import Backtest, Strategy
import yfinance as yf
import pandas as pd
import math
import warnings
warnings.filterwarnings('ignore')

class Mean_Reversion(Strategy) :
    amount_allocated_per_trade = 0.00  # default
    ma_period =0 # default
    buy_threshold=0.0 # default
    sell_threshold=0.0 # default
    stop_loss_enable = False # default
    stop_loss_pct = 0 # default
    take_profit_pct=0 # default
    def init(self) :
        self.ma = self.I(lambda x: pd.Series(x).rolling(self.ma_period).mean(), self.data.Close)
        self.total_days = len(self.data)
    def next(self) :
        count_days = len(self.data)
        if count_days > (self.ma_period+1) :
            current_price = self.data.Close[-1]
            current_ma = self.ma[-1]
            if current_price<= current_ma*(1-self.buy_threshold) :
                n_shares = math.floor(self.amount_allocated_per_trade/current_price)
                if n_shares>0 :
                    if self.stop_loss_enable :
                        stop_loss_price = current_price*(1-self.stop_loss_pct)
                        take_profit_price = current_price*(1+self.take_profit_pct)
                        self.buy(size = n_shares, sl = stop_loss_price, tp = take_profit_price)
                    else :
                        take_profit_price = current_ma*(1+self.sell_threshold)
                        self.buy(size = n_shares, tp =take_profit_price)
        if count_days == self.total_days-1 :
            if self.position: 
                self.position.close()



'''
############################################################################################
#These parameters come from interface afterwards
n_years_data = 1
n_months_data = 0
capital_amount = 100000
company = 'nvda'
percentage_of_capital_allocated_per_trade = 0.1
ma_period = 20
buy_threshold = 0.05     # Buy when price is 5% BELOW MA
sell_threshold = 0.05    # Sell when price is 5% ABOVE MA
stop_loss_enable = True
stop_loss_pct = 0.05
take_profit_pct = 0.10
############################################################################################


############################################################################################
#This part should be in the interface code
amount_allocated_per_trade = percentage_of_capital_allocated_per_trade*capital_amount
symbol = yf.Ticker(company)
if n_months_data ==0 :
    price_data = symbol.history(interval="1d", period = str(n_years_data)+'y')
else :
    price_data = symbol.history(interval="1d", period = str(n_months_data)+'mo')
number_of_investing_days =0


Mean_Reversion.amount_allocated_per_trade = amount_allocated_per_trade
Mean_Reversion.ma_period = ma_period
Mean_Reversion.buy_threshold = buy_threshold
Mean_Reversion.sell_threshold = sell_threshold
Mean_Reversion.stop_loss_enable = stop_loss_enable
Mean_Reversion.stop_loss_pct = stop_loss_pct
Mean_Reversion.take_profit_pct = take_profit_pct
############################################################################################


############################################################################################
#Runnning Backtest and Getting Results
bt = Backtest(
    price_data, 
    Mean_Reversion, 
    cash=capital_amount,
    trade_on_close=True
)

stats = bt.run()
bt.plot()

print(stats)


trades = stats["_trades"]

price_paid = trades["Size"]*trades["EntryPrice"]
total_invested = price_paid.sum()
total_PnL = trades["PnL"].sum()
total_shares = trades["Size"].sum()

print("Total number of shares bought", total_shares)
print("Total investment:", total_invested)
print("Total Profit/Loss:", total_PnL)

############################################################################################
'''