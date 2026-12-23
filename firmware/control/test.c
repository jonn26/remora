#include "n1_sequence.h"
#include <stdio.h>
#include <assert.h>
#include <limits.h>
enum fault { GOOD, LOW, CAP_ONLY, A_OPEN, B_OPEN, BUS, DROOP, OVERCURRENT, SWITCH_FAULT,
             WRONG_ADDRESS, SHORT_PULSE, STUCK, PERMIT_LOSS, NO_CURRENT, NO_PULSE, BAD_RAIL };
static enum fault problem;
static unsigned calls,addr,word;
static uint32_t us,pulse;
static bool link_on,pwr,en,pin;
static void link(bool b){link_on=b;}
static void power(bool b){assert(!b || link_on);pwr=b;}
static void arm(bool b){assert(!b || (link_on && pwr && addr));en=b;}
static void fire(bool b){
    if (b) {
        assert(!pin && en && pwr && link_on && calls<7 && problem!=A_OPEN && problem!=B_OPEN);
        assert(addr==2*calls+2-((word>>calls)&1));
        ++calls;pulse=us;
    }
    pin=b;
}
static void delay(unsigned dt){us+=dt;}
static bool battery(void){return problem!=CAP_ONLY;}
static int sys(void){return problem==LOW?3499:3700;}
static bool init(void){addr=0;return problem!=A_OPEN;}
static bool select_addr(unsigned a){assert(!en);addr=a;return true;}
static uint32_t now(void){return us;}
static bool get(n1_sample *s){
    if (problem==BUS && calls==3) return false;
    uint32_t t=us-pulse;
    bool w=en && calls>0 && t<(problem==SHORT_PULSE?7000u:problem==STUCK?50000u:21000u)
           && problem!=NO_PULSE;
    *s=(n1_sample){.address=(problem==WRONG_ADDRESS && addr)?0:addr,
        .permit=en && problem!=B_OPEN && !(problem==PERMIT_LOSS && w),
        .window=w,.shunt_ma=w?(problem==OVERCURRENT?65:problem==NO_CURRENT?0:38):0,
        .sys_mv=(w && problem==DROOP)?3300:sys(),.fault_n=!(w && problem==SWITCH_FAULT),
        .rail_mv=(w && problem==BAD_RAIL)?4600:5000};
    return true;
}
static const n1_io sim={link,power,arm,fire,delay,battery,sys,init,select_addr,get,now};
static void off(void){assert(!pwr && !link_on && !en && !pin);}
int main(void){
    unsigned accepted=0;
    for(word=0;word<=128;word++) {
        bool lock=false;
        us=UINT32_MAX-11000;calls=0;
        n1_result r=n1_configure(&sim,word,&lock);
        if(r==N1_VERIFY_CONTACTS){assert(calls==7 && lock);accepted++;}
        else assert(r==N1_REJECTED && !calls && !lock);
        off();
    }
    assert(accepted==40);
    word=2;
    for(problem=LOW;problem<=BAD_RAIL;problem++){
        calls=0;us=0;bool lock=false;
        n1_result r=n1_configure(&sim,word,&lock);
        off();
        if(problem==CAP_ONLY || problem==LOW){assert(r==N1_REJECTED && !calls);continue;}
        assert(r==N1_FAULT && lock);
        unsigned c=calls;assert(n1_configure(&sim,word,&lock)==N1_REJECTED && calls==c);off();
    }
    printf("Mock only. 40 legal words passed, 89 other words rejected. %d fault / rejection cases returned outputs off.\n",BAD_RAIL);
}
