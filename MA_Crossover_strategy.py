'''
- Golden crossover: shorter MA crosses longer MA from bottom
- Death crossover: longer MA crosses shorter MA from bottom
- Buy at golden crossover, Sell at Death crossover
'''

import yfinance as yf
import pandas as pd
from backtesting import Backtest, Strategy
import math
import warnings
warnings.filterwarnings('ignore')


class MA_Cross(Strategy) :
    amount_allocated_per_trade = 0.00  #default
    short_ma_period = 0 #default
    long_ma_period = 0 #default
    stop_loss_enable = False # default
    stop_loss_pct = 0 # default
    take_profit_pct=0 # default


    def init(self) :
        self.short_ma = self.I(lambda x: pd.Series(x).rolling(self.short_ma_period).mean(), self.data.Close)
        self.long_ma = self.I(lambda x: pd.Series(x).rolling(self.long_ma_period).mean(), self.data.Close)
        self.total_days = len(self.data)

    def next(self) :
        count_days = len(self.data)
        if count_days > (self.long_ma_period+1) :
            current_price = self.data.Close[-1]
            golden_cross = self.short_ma[-2]<self.long_ma[-2] and self.short_ma[-1]>self.long_ma[-1]
            death_cross = self.short_ma[-2]>self.long_ma[-2] and self.short_ma[-1]<self.long_ma[-1]
            if golden_cross :
                n_shares = math.floor(self.amount_allocated_per_trade/current_price)
                if n_shares>0 :
                    if self.stop_loss_enable :
                        stop_loss_price = current_price*(1-self.stop_loss_pct)
                        take_profit_price = current_price*(1+self.take_profit_pct)
                        self.buy(size = n_shares, sl = stop_loss_price, tp = take_profit_price)
                    else :
                        self.buy(size = n_shares)
            elif death_cross :
                if self.position :
                    self.position.close()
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
short_ma_period = 10
long_ma_period = 20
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


MA_Cross.amount_allocated_per_trade = amount_allocated_per_trade
MA_Cross.short_ma_period = short_ma_period
MA_Cross.long_ma_period = long_ma_period
MA_Cross.stop_loss_enable = stop_loss_enable
MA_Cross.stop_loss_pct = stop_loss_pct
MA_Cross.take_profit_pct = take_profit_pct
############################################################################################


############################################################################################
#Runnning Backtest and Getting Results
bt = Backtest(
    price_data, 
    MA_Cross, 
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