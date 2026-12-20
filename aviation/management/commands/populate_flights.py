import logging
from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from aviation.models import Airport, Flight

logger = logging.getLogger(__name__)

REALISTIC_SCHEDULE = [
    # (airline, flight_number, origin_iata, dest_iata, dep_time, arr_time, days)
    # Morning flights (5 AM - 11:59 AM)
    ("Buddha Air", "U4101", "KTM", "PHH", "06:30", "07:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4103", "KTM", "PHH", "07:00", "07:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4105", "KTM", "PHH", "07:30", "08:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4107", "KTM", "PHH", "08:00", "08:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4109", "KTM", "PHH", "08:30", "09:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4111", "KTM", "PHH", "09:00", "09:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4113", "KTM", "PHH", "09:30", "10:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4115", "KTM", "PHH", "10:00", "10:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4117", "KTM", "PHH", "10:30", "11:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4119", "KTM", "PHH", "11:00", "11:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4121", "KTM", "BWA", "06:30", "07:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4123", "KTM", "BWA", "07:30", "08:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4125", "KTM", "BWA", "08:30", "09:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4127", "KTM", "BWA", "09:30", "10:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4129", "KTM", "BWA", "10:30", "11:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4131", "KTM", "BWA", "11:30", "12:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4133", "KTM", "BIR", "07:00", "07:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4135", "KTM", "BIR", "09:00", "09:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4137", "KTM", "BIR", "11:00", "11:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4139", "KTM", "KEP", "07:30", "08:20", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4141", "KTM", "KEP", "10:00", "10:50", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4143", "KTM", "DHI", "08:00", "09:10", [1,3,5]),
    ("Buddha Air", "U4145", "KTM", "BDP", "09:00", "09:45", [0,2,4,6]),
    ("Buddha Air", "U4147", "KTM", "JKR", "10:30", "11:10", [1,4]),
    ("Buddha Air", "U4149", "KTM", "SIF", "11:00", "11:30", [0,3,6]),
    ("Yeti Airlines", "YT801", "KTM", "PHH", "06:00", "06:40", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT803", "KTM", "PHH", "06:45", "07:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT805", "KTM", "PHH", "07:15", "07:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT807", "KTM", "PHH", "07:45", "08:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT809", "KTM", "PHH", "08:15", "08:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT811", "KTM", "PHH", "08:45", "09:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT813", "KTM", "PHH", "09:15", "09:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT815", "KTM", "PHH", "09:45", "10:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT817", "KTM", "PHH", "10:15", "10:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT819", "KTM", "PHH", "10:45", "11:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT821", "KTM", "PHH", "11:15", "11:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT823", "KTM", "BWA", "06:30", "07:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT825", "KTM", "BWA", "08:00", "08:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT827", "KTM", "BWA", "09:30", "10:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT829", "KTM", "BWA", "11:00", "11:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT831", "KTM", "BIR", "07:00", "07:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT833", "KTM", "BIR", "09:30", "10:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT835", "KTM", "KEP", "08:00", "08:50", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT837", "KTM", "DHI", "08:30", "09:40", [1,3,5]),
    ("Yeti Airlines", "YT839", "KTM", "BDP", "10:00", "10:45", [0,2,4,6]),
    ("Shree Airlines", "N901", "KTM", "PHH", "06:30", "07:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N903", "KTM", "PHH", "08:00", "08:40", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N905", "KTM", "PHH", "09:30", "10:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N907", "KTM", "PHH", "11:00", "11:40", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N909", "KTM", "BWA", "07:00", "07:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N911", "KTM", "BWA", "09:00", "09:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N913", "KTM", "BWA", "11:00", "11:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N915", "KTM", "BIR", "07:30", "08:15", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N917", "KTM", "BIR", "10:00", "10:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N919", "KTM", "KEP", "08:30", "09:20", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N921", "KTM", "DHI", "09:00", "10:10", [1,3,5]),
    ("Shree Airlines", "N923", "KTM", "SIF", "10:30", "11:00", [0,2,4,6]),
    # Afternoon flights (12 PM - 4:59 PM)
    ("Buddha Air", "U4151", "KTM", "PHH", "12:00", "12:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4153", "KTM", "PHH", "12:30", "13:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4155", "KTM", "PHH", "13:00", "13:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4157", "KTM", "PHH", "13:30", "14:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4159", "KTM", "PHH", "14:00", "14:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4161", "KTM", "PHH", "14:30", "15:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4163", "KTM", "PHH", "15:00", "15:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4165", "KTM", "PHH", "15:30", "16:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4167", "KTM", "PHH", "16:00", "16:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4169", "KTM", "BWA", "12:30", "13:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4171", "KTM", "BWA", "14:00", "14:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4173", "KTM", "BWA", "15:30", "16:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4175", "KTM", "BIR", "12:00", "12:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4177", "KTM", "BIR", "14:30", "15:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4179", "KTM", "KEP", "13:00", "13:50", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4181", "KTM", "KEP", "15:30", "16:20", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4183", "KTM", "DHI", "14:00", "15:10", [1,3,5]),
    ("Buddha Air", "U4185", "KTM", "BDP", "15:00", "15:45", [0,2,4,6]),
    ("Yeti Airlines", "YT841", "KTM", "PHH", "12:15", "12:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT843", "KTM", "PHH", "13:15", "13:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT845", "KTM", "PHH", "14:15", "14:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT847", "KTM", "PHH", "15:15", "15:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT849", "KTM", "PHH", "16:15", "16:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT851", "KTM", "BWA", "12:30", "13:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT853", "KTM", "BWA", "14:00", "14:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT855", "KTM", "BWA", "15:30", "16:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT857", "KTM", "BIR", "12:00", "12:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT859", "KTM", "BIR", "14:30", "15:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT861", "KTM", "KEP", "13:00", "13:50", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT863", "KTM", "DHI", "14:30", "15:40", [1,3,5]),
    ("Yeti Airlines", "YT865", "KTM", "BDP", "15:00", "15:45", [0,2,4,6]),
    ("Shree Airlines", "N925", "KTM", "PHH", "12:30", "13:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N927", "KTM", "PHH", "14:00", "14:40", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N929", "KTM", "PHH", "15:30", "16:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N931", "KTM", "BWA", "13:00", "13:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N933", "KTM", "BWA", "15:00", "15:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N935", "KTM", "BIR", "12:30", "13:15", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N937", "KTM", "BIR", "15:00", "15:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N939", "KTM", "KEP", "13:30", "14:20", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N941", "KTM", "SIF", "14:00", "14:30", [1,3,5]),
    # Evening flights (5 PM - 8:59 PM)
    ("Buddha Air", "U4187", "KTM", "PHH", "17:00", "17:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4189", "KTM", "PHH", "17:30", "18:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4191", "KTM", "PHH", "18:00", "18:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4193", "KTM", "PHH", "18:30", "19:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4195", "KTM", "PHH", "19:00", "19:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4197", "KTM", "PHH", "19:30", "20:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4199", "KTM", "BWA", "17:30", "18:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4201", "KTM", "BWA", "19:00", "19:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4203", "KTM", "BIR", "17:00", "17:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4205", "KTM", "BIR", "19:00", "19:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4207", "KTM", "KEP", "17:30", "18:20", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4209", "KTM", "KEP", "19:30", "20:20", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT867", "KTM", "PHH", "17:15", "17:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT869", "KTM", "PHH", "18:15", "18:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT871", "KTM", "PHH", "19:15", "19:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT873", "KTM", "PHH", "20:15", "20:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT875", "KTM", "BWA", "17:30", "18:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT877", "KTM", "BWA", "19:00", "19:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT879", "KTM", "BIR", "17:00", "17:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT881", "KTM", "BIR", "19:00", "19:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT883", "KTM", "KEP", "17:30", "18:20", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT885", "KTM", "KEP", "19:30", "20:20", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N943", "KTM", "PHH", "17:30", "18:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N945", "KTM", "PHH", "19:00", "19:40", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N947", "KTM", "BWA", "18:00", "18:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N949", "KTM", "BIR", "17:30", "18:15", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N951", "KTM", "KEP", "18:30", "19:20", [0,1,2,3,4,5,6]),
    # Night flights (9 PM - 11:59 PM) - domestic
    ("Buddha Air", "U4211", "KTM", "PHH", "21:00", "21:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4213", "KTM", "PHH", "22:00", "22:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4215", "KTM", "PHH", "23:00", "23:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4217", "KTM", "BWA", "21:30", "22:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4219", "KTM", "BWA", "22:30", "23:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4221", "KTM", "BIR", "21:00", "21:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4223", "KTM", "KEP", "22:00", "22:50", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT887", "KTM", "PHH", "21:15", "21:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT889", "KTM", "PHH", "22:15", "22:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT891", "KTM", "PHH", "23:15", "23:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT893", "KTM", "BWA", "21:30", "22:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT895", "KTM", "BWA", "22:30", "23:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT897", "KTM", "BIR", "21:00", "21:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT899", "KTM", "KEP", "22:00", "22:50", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N953", "KTM", "PHH", "21:30", "22:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N955", "KTM", "PHH", "22:30", "23:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N957", "KTM", "PHH", "23:30", "00:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N959", "KTM", "BWA", "22:00", "22:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N961", "KTM", "BIR", "21:30", "22:15", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N963", "KTM", "KEP", "22:30", "23:20", [0,1,2,3,4,5,6]),
    # Midnight flights (12 AM - 4:59 AM) - domestic only
    ("Buddha Air", "U4301", "KTM", "PHH", "00:30", "01:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4303", "KTM", "PHH", "02:00", "02:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4305", "KTM", "PHH", "03:30", "04:10", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT901", "KTM", "PHH", "00:45", "01:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT903", "KTM", "PHH", "02:15", "02:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT905", "KTM", "PHH", "03:45", "04:25", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N971", "KTM", "PHH", "01:00", "01:40", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N973", "KTM", "PHH", "02:30", "03:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N975", "KTM", "PHH", "04:00", "04:40", [0,1,2,3,4,5,6]),
    # Return flights (domestic)
    ("Buddha Air", "U4102", "PHH", "KTM", "07:30", "08:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4104", "PHH", "KTM", "08:00", "08:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4106", "PHH", "KTM", "08:30", "09:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4108", "PHH", "KTM", "09:00", "09:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4110", "PHH", "KTM", "09:30", "10:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4112", "PHH", "KTM", "10:00", "10:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4114", "PHH", "KTM", "10:30", "11:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4116", "PHH", "KTM", "11:00", "11:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4118", "PHH", "KTM", "11:30", "12:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4120", "PHH", "KTM", "12:00", "12:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4122", "BWA", "KTM", "07:30", "08:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4124", "BWA", "KTM", "08:30", "09:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4126", "BWA", "KTM", "09:30", "10:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4128", "BWA", "KTM", "10:30", "11:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4130", "BWA", "KTM", "11:30", "12:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4132", "BWA", "KTM", "12:30", "13:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4134", "BIR", "KTM", "08:00", "08:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4136", "BIR", "KTM", "10:00", "10:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4138", "BIR", "KTM", "12:00", "12:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4140", "KEP", "KTM", "08:40", "09:30", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4142", "KEP", "KTM", "11:10", "12:00", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4144", "DHI", "KTM", "09:30", "10:40", [1,3,5]),
    ("Buddha Air", "U4146", "BDP", "KTM", "10:00", "10:45", [0,2,4,6]),
    ("Buddha Air", "U4148", "JKR", "KTM", "11:30", "12:10", [1,4]),
    ("Buddha Air", "U4150", "SIF", "KTM", "11:40", "12:10", [0,3,6]),
    ("Yeti Airlines", "YT802", "PHH", "KTM", "07:00", "07:40", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT804", "PHH", "KTM", "07:45", "08:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT806", "PHH", "KTM", "08:15", "08:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT808", "PHH", "KTM", "08:45", "09:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT810", "PHH", "KTM", "09:15", "09:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT812", "PHH", "KTM", "09:45", "10:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT814", "PHH", "KTM", "10:15", "10:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT816", "PHH", "KTM", "10:45", "11:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT818", "PHH", "KTM", "11:15", "11:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT820", "PHH", "KTM", "11:45", "12:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT822", "PHH", "KTM", "12:15", "12:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT824", "BWA", "KTM", "07:30", "08:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT826", "BWA", "KTM", "09:00", "09:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT828", "BWA", "KTM", "10:30", "11:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT830", "BWA", "KTM", "12:00", "12:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT832", "BIR", "KTM", "08:00", "08:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT834", "BIR", "KTM", "10:30", "11:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT836", "KEP", "KTM", "09:10", "10:00", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT838", "DHI", "KTM", "10:00", "11:10", [1,3,5]),
    ("Yeti Airlines", "YT840", "BDP", "KTM", "11:00", "11:45", [0,2,4,6]),
    ("Shree Airlines", "N902", "PHH", "KTM", "07:30", "08:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N904", "PHH", "KTM", "09:00", "09:40", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N906", "PHH", "KTM", "10:30", "11:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N908", "PHH", "KTM", "12:00", "12:40", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N910", "BWA", "KTM", "08:00", "08:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N912", "BWA", "KTM", "10:00", "10:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N914", "BWA", "KTM", "12:00", "12:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N916", "BIR", "KTM", "08:30", "09:15", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N918", "BIR", "KTM", "11:00", "11:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N920", "KEP", "KTM", "09:40", "10:30", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N922", "DHI", "KTM", "10:30", "11:40", [1,3,5]),
    ("Shree Airlines", "N924", "SIF", "KTM", "11:10", "11:40", [0,2,4,6]),
    # Afternoon return flights
    ("Buddha Air", "U4152", "PHH", "KTM", "13:00", "13:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4154", "PHH", "KTM", "13:30", "14:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4156", "PHH", "KTM", "14:00", "14:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4158", "PHH", "KTM", "14:30", "15:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4160", "PHH", "KTM", "15:00", "15:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4162", "PHH", "KTM", "15:30", "16:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4164", "PHH", "KTM", "16:00", "16:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4166", "PHH", "KTM", "16:30", "17:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4168", "PHH", "KTM", "17:00", "17:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4170", "BWA", "KTM", "13:30", "14:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4172", "BWA", "KTM", "15:00", "15:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4174", "BWA", "KTM", "16:30", "17:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4176", "BIR", "KTM", "13:00", "13:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4178", "BIR", "KTM", "15:30", "16:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4180", "KEP", "KTM", "14:10", "15:00", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4182", "KEP", "KTM", "16:40", "17:30", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4184", "DHI", "KTM", "15:30", "16:40", [1,3,5]),
    ("Buddha Air", "U4186", "BDP", "KTM", "16:00", "16:45", [0,2,4,6]),
    ("Yeti Airlines", "YT842", "PHH", "KTM", "13:15", "13:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT844", "PHH", "KTM", "14:15", "14:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT846", "PHH", "KTM", "15:15", "15:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT848", "PHH", "KTM", "16:15", "16:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT850", "PHH", "KTM", "17:15", "17:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT852", "BWA", "KTM", "13:30", "14:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT854", "BWA", "KTM", "15:00", "15:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT856", "BWA", "KTM", "16:30", "17:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT858", "BIR", "KTM", "13:00", "13:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT860", "BIR", "KTM", "15:30", "16:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT862", "KEP", "KTM", "14:10", "15:00", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT864", "DHI", "KTM", "16:00", "17:10", [1,3,5]),
    ("Yeti Airlines", "YT866", "BDP", "KTM", "16:00", "16:45", [0,2,4,6]),
    ("Shree Airlines", "N926", "PHH", "KTM", "13:30", "14:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N928", "PHH", "KTM", "15:00", "15:40", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N930", "PHH", "KTM", "16:30", "17:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N932", "BWA", "KTM", "14:00", "14:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N934", "BWA", "KTM", "16:00", "16:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N936", "BIR", "KTM", "13:30", "14:15", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N938", "BIR", "KTM", "16:00", "16:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N940", "KEP", "KTM", "14:40", "15:30", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N942", "SIF", "KTM", "14:40", "15:10", [1,3,5]),
    # Evening return flights
    ("Buddha Air", "U4188", "PHH", "KTM", "18:00", "18:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4190", "PHH", "KTM", "18:30", "19:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4192", "PHH", "KTM", "19:00", "19:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4194", "PHH", "KTM", "19:30", "20:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4196", "PHH", "KTM", "20:00", "20:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4198", "PHH", "KTM", "20:30", "21:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4200", "BWA", "KTM", "18:30", "19:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4202", "BWA", "KTM", "20:00", "20:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4204", "BIR", "KTM", "18:00", "18:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4206", "BIR", "KTM", "20:00", "20:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4208", "KEP", "KTM", "18:40", "19:30", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4210", "KEP", "KTM", "20:40", "21:30", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT868", "PHH", "KTM", "18:15", "18:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT870", "PHH", "KTM", "19:15", "19:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT872", "PHH", "KTM", "20:15", "20:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT874", "PHH", "KTM", "21:15", "21:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT876", "BWA", "KTM", "18:30", "19:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT878", "BWA", "KTM", "20:00", "20:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT880", "BIR", "KTM", "18:00", "18:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT882", "BIR", "KTM", "20:00", "20:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT884", "KEP", "KTM", "18:40", "19:30", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT886", "KEP", "KTM", "20:40", "21:30", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N944", "PHH", "KTM", "18:30", "19:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N946", "PHH", "KTM", "20:00", "20:40", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N948", "BWA", "KTM", "19:00", "19:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N950", "BIR", "KTM", "18:30", "19:15", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N952", "KEP", "KTM", "19:40", "20:30", [0,1,2,3,4,5,6]),
    # Night return flights
    ("Buddha Air", "U4212", "PHH", "KTM", "22:00", "22:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4214", "PHH", "KTM", "23:00", "23:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4216", "PHH", "KTM", "00:00", "00:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4218", "BWA", "KTM", "22:30", "23:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4220", "BWA", "KTM", "23:30", "00:15", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4222", "BIR", "KTM", "22:00", "22:45", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4224", "KEP", "KTM", "23:10", "00:00", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT888", "PHH", "KTM", "22:15", "22:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT890", "PHH", "KTM", "23:15", "23:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT892", "PHH", "KTM", "00:15", "00:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT894", "BWA", "KTM", "22:30", "23:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT896", "BWA", "KTM", "23:30", "00:15", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT898", "BIR", "KTM", "22:00", "22:45", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT900", "KEP", "KTM", "23:10", "00:00", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N954", "PHH", "KTM", "22:30", "23:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N956", "PHH", "KTM", "23:30", "00:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N958", "PHH", "KTM", "00:30", "01:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N960", "BWA", "KTM", "23:00", "23:45", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N962", "BIR", "KTM", "22:30", "23:15", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N964", "KEP", "KTM", "23:40", "00:30", [0,1,2,3,4,5,6]),
    # Midnight return flights
    ("Buddha Air", "U4302", "PHH", "KTM", "01:30", "02:10", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4304", "PHH", "KTM", "03:00", "03:40", [0,1,2,3,4,5,6]),
    ("Buddha Air", "U4306", "PHH", "KTM", "04:30", "05:10", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT902", "PHH", "KTM", "01:45", "02:25", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT904", "PHH", "KTM", "03:15", "03:55", [0,1,2,3,4,5,6]),
    ("Yeti Airlines", "YT906", "PHH", "KTM", "04:45", "05:25", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N972", "PHH", "KTM", "02:00", "02:40", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N974", "PHH", "KTM", "03:30", "04:10", [0,1,2,3,4,5,6]),
    ("Shree Airlines", "N976", "PHH", "KTM", "05:00", "05:40", [0,1,2,3,4,5,6]),
]


class Command(BaseCommand):
    help = "Populate realistic flight schedules for Nepal airports"

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=7,
            help="Number of days to generate schedule for (default: 7)",
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Clear existing flights before adding new ones",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview flights without saving to database",
        )

    def handle(self, *args, **options):
        days = options["days"]
        clear = options["clear"]
        dry_run = options["dry_run"]

        if clear and not dry_run:
            Flight.objects.all().delete()
            self.stdout.write("Cleared existing flights")

        # Build airport lookup
        airports = {a.iata_code: a for a in Airport.objects.filter(country='Nepal')}

        start_date = timezone.localdate()
        total_created = 0
        total_skipped = 0

        for day_offset in range(days):
            current_date = start_date + timedelta(days=day_offset)
            weekday = current_date.weekday()  # 0=Monday, 6=Sunday

            for (airline, flight_number, origin_iata, dest_iata, dep_str, arr_str, operating_days) in REALISTIC_SCHEDULE:
                if weekday not in operating_days:
                    continue

                origin = airports.get(origin_iata)
                destination = airports.get(dest_iata)

                if not origin or not destination:
                    continue

                dep_time = datetime.strptime(dep_str, "%H:%M").time()
                arr_time = datetime.strptime(arr_str, "%H:%M").time()

                scheduled_at = timezone.make_aware(datetime.combine(current_date, dep_time))

                # Handle overnight arrivals
                if arr_time <= dep_time:
                    arr_date = current_date + timedelta(days=1)
                else:
                    arr_date = current_date
                scheduled_arrival_at = timezone.make_aware(datetime.combine(arr_date, arr_time))

                if Flight.objects.filter(flight_number=flight_number, scheduled_at=scheduled_at, origin=origin).exists():
                    total_skipped += 1
                    continue

                if dry_run:
                    self.stdout.write(
                        f"  Would create: {airline} {flight_number} "
                        f"{origin_iata}->{dest_iata} on {current_date} at {dep_str}"
                    )
                else:
                    Flight.objects.create(
                        airline=airline,
                        flight_number=flight_number,
                        aircraft_type=Flight.aircraft_type_for(airline, origin, destination),
                        origin=origin,
                        destination=destination,
                        scheduled_at=scheduled_at,
                        scheduled_arrival_at=scheduled_arrival_at,
                        status=Flight.Status.SCHEDULED,
                    )
                    total_created += 1

        if dry_run:
            self.stdout.write(self.style.SUCCESS(f"\nDry run complete. Would create {total_created} new flights."))
        else:
            self.stdout.write(self.style.SUCCESS(f"\nDone! Created {total_created} new flights, skipped {total_skipped} duplicates."))