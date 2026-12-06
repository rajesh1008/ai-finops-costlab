from decimal import Decimal as D
from costlab.decision_views import first_period_views

if __name__ == '__main__':
    for labour, accepted in [('1500', 4000), ('1000', 3200)]:
        print(first_period_views(commitment=D('12000'), periods=12, usage=D('2400'), credit=D('400'), labour=D(labour), attempts=5000, accepted=accepted))
