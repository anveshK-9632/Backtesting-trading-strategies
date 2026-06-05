'''
This strategy leverages price gaps that occur between the previous day’s close
and the current day’s open.
Strategy Logic:
- Identify gap-ups or gap-downs beyond a certain threshold.
- Enter a trade in the direction of the gap or against it (mean-reverting).
- Close the trade at the end of the day or after a small gain.
'''


from backtesting import Backtest, Strategy
import yfinance as yf
import warnings
warnings.filterwarnings('ignore')
import math

class GAP(Strategy) :
    amount_allocated_per_trade = 0.00  #default
    gap_needed_to_trade=0.0 #default
    stop_loss_enable = False # default
    stop_loss_pct = 0 # default
    take_profit_pct=0 # default
    def init(self) :
        self.total_days = len(self.data)
    def next(self):
        count_days = len(self.data)
        if count_days>1 :
            today_open_price = self.data.Open[-1]
            yesterday_close_price = self.data.Close[-2]
            if self.stop_loss_enable and today_open_price > yesterday_close_price * (1+self.gap_needed_to_trade):  # if today's open>esterday's close; then buy
                n_shares = math.floor(self.amount_allocated_per_trade/today_open_price)
                stop_loss_price = today_open_price * (1 - self.stop_loss_pct)
                take_profit_price = today_open_price * (1 + self.take_profit_pct)
                if n_shares>0 :
                    self.buy(size = n_shares, limit = today_open_price, sl = stop_loss_price, tp = take_profit_price)
        if count_days == self.total_days-1:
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
gap_needed_to_trade = 0.01
stop_loss_enable = True # This is default True for Gap Strategy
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


GAP.amount_allocated_per_trade = amount_allocated_per_trade
GAP.gap_needed_to_trade = gap_needed_to_trade
GAP.stop_loss_enable = stop_loss_enable
GAP.stop_loss_pct = stop_loss_pct
GAP.take_profit_pct = take_profit_pct
############################################################################################





############################################################################################
#Runnning Backtest and Getting Results
bt = Backtest(
    price_data, 
    GAP, 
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