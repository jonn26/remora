/* N1-B portable cold configuration sequence. No board access until a hardware adapter exists.
 * Each operation must have a bounded timeout. Software cannot release the external RF inhibit. */
#include <stdbool.h>
#include <stdint.h>

typedef enum {
    N1_REJECTED, N1_FAULT, N1_VERIFY_CONTACTS
} n1_result;

typedef struct {
    int sys_mv, rail_mv, shunt_ma;
    unsigned address;  /* actual U9 output register, never an echo of the command */
    bool fault_n, permit, window;
} n1_sample;

typedef struct {
    /* Pin callbacks must work even if the bus is dead. link(false) also floats the I2C pins. */
    void (*link)(bool);
    void (*power)(bool);
    void (*arm)(bool);
    void (*trigger)(bool);
    void (*delay_us)(unsigned);
    bool (*battery_mode)(void);  /* independently qualified J4 1-2 profile */
    int (*sys_mv)(void);
    bool (*init_park)(void);     /* bounded startup, supervisor ready, address = 0 */
    bool (*select)(unsigned);    /* write address with ARM low */
    bool (*read)(n1_sample *);
    uint32_t (*now_us)(void);
} n1_io;

static inline bool n1_setting(unsigned bits) {
    if (bits>127) return false;
    switch (bits & 15u) {
        case 0: case 2: case 10: case 6: case 1: return true;
        default: return false;
    }
}
static inline bool n1_source_ok(int mv) { return mv>=3500 && mv<=4250; }

static inline void n1_cut(const n1_io *io) {
    io->trigger(false);
    io->arm(false);
    io->power(false);
    io->link(false);
}

static inline bool n1_monitor(const n1_io *io, unsigned addr, bool arm, n1_sample *s) {
    return io->read(s) && s->fault_n && n1_source_ok(s->sys_mv)
        && s->rail_mv>=4750 && s->rail_mv<=5250 && s->address==addr
        && s->permit==arm;
}
static inline bool n1_idle(const n1_io *io, unsigned addr, bool arm) {
    n1_sample s;
    return n1_monitor(io,addr,arm,&s) && !s.window && s.shunt_ma>=-6 && s.shunt_ma<=6;
}
/* The caller owns an exclusive session and persistent lockout. It must not retry interrupted writes. */
static inline n1_result n1_configure(const n1_io *io, unsigned bits, bool *lockout) {
    n1_cut(io);
    if (*lockout || !n1_setting(bits) || !io->battery_mode() || !n1_source_ok(io->sys_mv()))
        return N1_REJECTED;
    *lockout=true;
    io->link(true);
    io->delay_us(2000);
    io->power(true);  /* proof A remains in series */
    if (!io->init_park() || !n1_idle(io,0,false)) goto fail;
    for(unsigned i=0;i<7;i++) {
        const unsigned addr=2*i+2-((bits>>i)&1u);
        if (!io->select(addr) || !n1_idle(io,addr,false)) goto fail;
        io->arm(true); /* permit also requires proof B */
        io->delay_us(500);
        if (!n1_idle(io,addr,true)) goto fail;
        const uint32_t start=io->now_us();
        io->trigger(true);
        io->delay_us(100);
        io->trigger(false);
        bool seen=false, valid_current=false, complete=false;
        /* Bounded polls, clock wrap safe. Adapter must sample quickly enough to see WINDOW. */
        for(unsigned poll=0;poll<80;poll++) {
            n1_sample s;
            io->delay_us(500);
            if(!n1_monitor(io,addr,true,&s)) goto fail;
            const uint32_t t=io->now_us()-start;
            if (t>35000 || s.shunt_ma>56 || s.shunt_ma < -6) goto fail;
            if(s.window) {
                seen=true;
                if(t>=4000 && t<=11000 && s.shunt_ma>=24) valid_current=true;
            } else if(seen) {
                if(t<12000 || !valid_current) goto fail;
                complete=true;
                break;
            } else if(t>=4000) goto fail;
        }
        if(!complete) goto fail;
        io->arm(false);
        io->delay_us(5000);
        if (!n1_idle(io,addr,false) || !io->select(0) || !n1_idle(io,0,false)) goto fail;
    }
    n1_cut(io);
    return N1_VERIFY_CONTACTS;
fail:
    n1_cut(io);
    return N1_FAULT;
}
