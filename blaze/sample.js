const SAMPLE = {
bookings: `property,owner,check_in,nights,payout,cleaning,payout_id
Palmetto 04,R. Alvarez,2026-09-02,3,612.40,95,PO-9101
Palmetto 04,R. Alvarez,2026-09-08,4,801.15,95,PO-9102
Condesa 11,M. Ortiz,2026-09-05,2,388.20,70,PO-9101
Condesa 11,M. Ortiz,2026-09-12,5,944.75,70,PO-9103
Roma Norte 2,M. Ortiz,2026-09-14,6,1210.00,85,PO-9104
Palmetto 04,R. Alvarez,2026-09-21,2,410.30,95,PO-9105
Palmetto 04,R. Alvarez,2026-09-24,0,-88.57,0,PO-9105`,
deposits: `date,amount,ref
2026-09-04,1000.60,PO-9101
2026-09-10,801.15,PO-9102
2026-09-14,944.75,PO-9103
2026-09-16,1185.00,PO-9104
2026-09-26,321.73,PO-9105
2026-09-29,64.00,PO-9188`,
expenses: `property,desc,amount
Palmetto 04,AC repair,140.00
Condesa 11,Linen restock,36.50
Juarez 7,Locksmith,55.00`
};
if (typeof module !== 'undefined') module.exports = SAMPLE;
