'''
- Dollar-cost averaging is the practice of systematically investing equal
  amounts of money at regular intervals, regardless of the price of a security.
- By buying regularly in up and down markets, investors buy more shares at
  lower prices and fewer shares at higher prices.
- Dollar-cost averaging aims to prevent a poorly timed lump sum investment
  at a potentially higher price.
'''




import math
import pandas as pd
from backtesting import Backtest, Strategy
import yfinance as yf
import warnings
warnings.filterwarnings('ignore')



class DCA(Strategy):
    amount_allocated_per_trade = 0.00  # default
    investing_day = -1 # default
    stop_loss_enable = False # default
    stop_loss_pct = 0 # default
    take_profit_pct=0 # default
    
    def init(self):
        self.day_of_week = self.data.index.dayofweek
        self.total_days = len(self.data)

    def next(self):
        count_days = len(self.data)
        current_day = self.data.index[-1].dayofweek
        target_day = self.investing_day
        current_price = self.data.Close[-1]
        if current_day ==  target_day:
            n_shares = math.floor(self.amount_allocated_per_trade/current_price)
            if (n_shares>0) :
                if self.stop_loss_enable :
                    stop_loss_price = current_price * (1 - self.stop_loss_pct)
                    take_profit_price = current_price * (1 + self.take_profit_pct)
                    print(stop_loss_price, take_profit_price)
                    self.buy(size = n_shares, sl = stop_loss_price, tp = take_profit_price)
                else :
                    self.buy(size= n_shares)
            
        if count_days == self.total_days-1:
            if self.position: 
                self.position.close()


'''
############################################################################################
#These parameters come from interface afterwards
n_years_data = 0
n_months_data = 6
capital_amount = 100000
company = 'nvda'
day = 'Tuesday'
amount_allocated_per_trade = 5000
stop_loss_enable = True
stop_loss_pct = 0.05
take_profit_pct = 0.10
############################################################################################


############################################################################################
#This part should be in the interface code
symbol = yf.Ticker(company)
if n_months_data ==0 :
    price_data = symbol.history(interval="1d", period = str(n_years_data)+'y')
else :
    price_data = symbol.history(interval="1d", period = str(n_months_data)+'mo')
number_of_investing_days =0
investing_day=-1
match day:
    case "Monday" :
        number_of_investing_days = (price_data.index.dayofweek == 0).sum()
        investing_day=0
    case "Tuesday" :
        number_of_investing_days = (price_data.index.dayofweek == 1).sum()
        investing_day=1
    case "Wednesday" :
        number_of_investing_days = (price_data.index.dayofweek == 2).sum()
        investing_day=2
    case "Thursday" :
        number_of_investing_days = (price_data.index.dayofweek == 3).sum()
        investing_day=3
    case "Friday" :
        number_of_investing_days = (price_data.index.dayofweek == 4).sum()
        investing_day=4

DCA.amount_allocated_per_trade = amount_allocated_per_trade
DCA.investing_day = investing_day
DCA.stop_loss_enable = stop_loss_enable
DCA.stop_loss_pct = stop_loss_pct
DCA.take_profit_pct = take_profit_pct
############################################################################################





############################################################################################
#Runnning Backtest and Getting Results
bt = Backtest(
    price_data, 
    DCA, 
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