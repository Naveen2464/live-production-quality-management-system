import math
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, desc

from app.models.all_models import (
    ProductionRecord, Machine, Frame, Shift, User, Customer,
    ApprovalStatusEnum, NCRecord, QualityRecord
)
from app.schemas.production import (
    ProductionRecordCreate, ProductionRecordUpdate, ProductionApprovalRequest
)
from app.services.audit_service import log_audit


class ProductionService:
    @staticmethod
    def calculate_cycle_times(static: float, mounting: float, rotational: float, dismantling: float) -> Tuple[float, float]:
        """Calculates total testing time (minutes) and cycle time (hours)."""
        total = round(float(static) + float(mounting) + float(rotational) + float(dismantling), 2)
        hours = round(total / 60.0, 4)
        return total, hours

    @classmethod
    def check_duplicate(
        cls,
        db: Session,
        machine_id: int,
        date_val: Any,
        shift_id: int,
        motor_serial_number: Optional[str] = None,
        exclude_id: Optional[int] = None
    ) -> None:
        """
        Enforces business duplicate rule:
        1. If motor_serial_number is provided, prevents duplicate testing of the SAME motor
           on the same test bench, date, and shift. Multiple distinct motors on the same bench
           during the same shift are fully supported and permitted.
        2. If motor_serial_number is not provided (legacy/fallback), checks (machine_id, date, shift).
        """
        query = db.query(ProductionRecord).filter(
            ProductionRecord.machine_id == machine_id,
            ProductionRecord.date == date_val,
            ProductionRecord.shift_id == shift_id,
            ProductionRecord.approval_status != ApprovalStatusEnum.REJECTED.value
        )
        if exclude_id:
            query = query.filter(ProductionRecord.id != exclude_id)
        
        if motor_serial_number and motor_serial_number.strip():
            # Check duplicate of the specific motor unit
            query = query.filter(ProductionRecord.motor_serial_number == motor_serial_number.strip())
            existing = query.first()
            if existing:
                machine = db.query(Machine).filter(Machine.id == machine_id).first()
                shift = db.query(Shift).filter(Shift.id == shift_id).first()
                machine_name = machine.machine_code if machine else str(machine_id)
                shift_name = shift.shift_name if shift else str(shift_id)
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Duplicate Record: Motor '{motor_serial_number}' has already been recorded on Test Bench '{machine_name}' on {date_val} for {shift_name} (Record ID #{existing.id})."
                )
        else:
            existing = query.first()
            if existing:
                machine = db.query(Machine).filter(Machine.id == machine_id).first()
                shift = db.query(Shift).filter(Shift.id == shift_id).first()
                machine_name = machine.machine_code if machine else str(machine_id)
                shift_name = shift.shift_name if shift else str(shift_id)
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Duplicate Record: Machine '{machine_name}' has an active production record on {date_val} for {shift_name} (Record ID #{existing.id})."
                )

    @classmethod
    def create_record(
        cls,
        db: Session,
        record_in: ProductionRecordCreate,
        username: str = "operator",
        user_id: Optional[int] = None,
        role: Optional[str] = "Operator",
        ip_address: Optional[str] = None
    ) -> ProductionRecord:
        # 1. Enforce Duplicate Prevention
        cls.check_duplicate(
            db,
            record_in.machine_id,
            record_in.date,
            record_in.shift_id,
            motor_serial_number=record_in.motor_serial_number
        )

        # 2. Strict Backend Time Calculation
        total_time, cycle_hours = cls.calculate_cycle_times(
            record_in.static_time,
            record_in.mounting_time,
            record_in.rotational_time,
            record_in.dismantling_time
        )

        # 3. Create ORM instance
        record = ProductionRecord(
            date=record_in.date,
            wo_number=record_in.wo_number,
            motor_serial_number=record_in.motor_serial_number,
            machine_id=record_in.machine_id,
            frame_id=record_in.frame_id,
            shift_id=record_in.shift_id,
            operator_id=record_in.operator_id,
            supervisor_id=record_in.supervisor_id,
            customer_id=record_in.customer_id,
            static_time=record_in.static_time,
            mounting_time=record_in.mounting_time,
            rotational_time=record_in.rotational_time,
            dismantling_time=record_in.dismantling_time,
            total_testing_time=total_time,
            cycle_time_hours=cycle_hours,
            test_result=record_in.test_result.upper(),
            nc_raised=record_in.nc_raised,
            rework_time=record_in.rework_time,
            approval_status=ApprovalStatusEnum.PENDING.value,
            notes=record_in.notes
        )

        db.add(record)
        db.flush()  # Flush to obtain record.id within transaction

        # 4. Atomic Quality & NC Record Creation when nc_raised = True
        if record_in.nc_raised:
            defect_desc = record_in.nc_description or record_in.notes or f"Non-conformance on Motor {record_in.motor_serial_number or record_in.machine_id}"
            cat = record_in.defect_category or "Mechanical"
            
            # Default quality engineer (user id 4 = Priya S. / Senior QE or admin)
            qe = db.query(User).join(User.role).filter(User.role.has(name="Quality Engineer")).first()
            qe_id = qe.id if qe else record_in.operator_id

            # Create Quality Record
            quality_rec = QualityRecord(
                production_record_id=record.id,
                machine_id=record_in.machine_id,
                defect_description=defect_desc,
                defect_category=cat,
                date_of_occurrence=record_in.date,
                responsible_department="Production",
                severity="HIGH" if record_in.test_result.upper() == "FAIL" else "MEDIUM",
                rework_minutes=record.rework_time,
                created_by_id=user_id or record_in.operator_id
            )
            db.add(quality_rec)
            db.flush()

            # Auto-generate formal NC Ticket
            year = datetime.now(timezone.utc).year
            last_nc = db.query(NCRecord).filter(NCRecord.nc_number.like(f"NC-{year}-%")).order_by(NCRecord.id.desc()).first()
            if last_nc and last_nc.nc_number:
                try:
                    seq = int(last_nc.nc_number.split("-")[-1]) + 1
                except Exception:
                    seq = 1
            else:
                seq = 1
            nc_num = f"NC-{year}-{seq:04d}"

            nc_rec = NCRecord(
                nc_number=nc_num,
                quality_record_id=quality_rec.id,
                production_record_id=record.id,
                machine_id=record_in.machine_id,
                title=f"NC on Run #{record.id} ({record_in.motor_serial_number or 'Motor'}): {cat}",
                description=defect_desc,
                defect_category=cat,
                classification="CRITICAL" if record_in.test_result.upper() == "FAIL" else "MAJOR",
                responsible_department="Production",
                quality_engineer_id=qe_id,
                status="OPEN"
            )
            db.add(nc_rec)
            db.flush()

        db.commit()
        db.refresh(record)

        # 5. Audit Log
        log_audit(
            db=db,
            action="CREATE",
            module="PRODUCTION",
            record_id=str(record.id),
            username=username,
            user_id=user_id or record_in.operator_id,
            role=role,
            new_values={
                "id": record.id,
                "date": str(record.date),
                "machine_id": record.machine_id,
                "total_testing_time": record.total_testing_time,
                "cycle_time_hours": record.cycle_time_hours,
                "test_result": record.test_result,
                "approval_status": record.approval_status
            },
            ip_address=ip_address
        )

        return record

    @classmethod
    def get_records(
        cls,
        db: Session,
        page: int = 1,
        page_size: int = 10,
        search: Optional[str] = None,
        machine_id: Optional[int] = None,
        shift_id: Optional[int] = None,
        customer_id: Optional[int] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        approval_status: Optional[str] = None
    ) -> Tuple[List[ProductionRecord], int, int]:
        query = db.query(ProductionRecord).options(
            joinedload(ProductionRecord.machine),
            joinedload(ProductionRecord.frame),
            joinedload(ProductionRecord.shift),
            joinedload(ProductionRecord.operator),
            joinedload(ProductionRecord.supervisor),
            joinedload(ProductionRecord.customer)
        )

        # Filters
        if machine_id:
            query = query.filter(ProductionRecord.machine_id == machine_id)
        if shift_id:
            query = query.filter(ProductionRecord.shift_id == shift_id)
        if customer_id:
            query = query.filter(ProductionRecord.customer_id == customer_id)
        if approval_status:
            query = query.filter(ProductionRecord.approval_status == approval_status.upper())
        if start_date:
            query = query.filter(ProductionRecord.date >= start_date)
        if end_date:
            query = query.filter(ProductionRecord.date <= end_date)
        
        # Free-text search on Machine code, Customer name, WO Number, or Motor Serial
        if search:
            search_pattern = f"%{search}%"
            query = query.join(ProductionRecord.machine).join(ProductionRecord.customer).filter(
                or_(
                    Machine.machine_code.ilike(search_pattern),
                    Machine.name.ilike(search_pattern),
                    Customer.customer_name.ilike(search_pattern),
                    Customer.customer_code.ilike(search_pattern),
                    ProductionRecord.wo_number.ilike(search_pattern),
                    ProductionRecord.motor_serial_number.ilike(search_pattern)
                )
            )

        total_count = query.count()
        total_pages = math.ceil(total_count / page_size) if total_count > 0 else 1

        offset = (page - 1) * page_size
        records = query.order_by(
            desc(ProductionRecord.date),
            desc(ProductionRecord.id)
        ).offset(offset).limit(page_size).all()

        return records, total_count, total_pages

    @classmethod
    def get_record_by_id(cls, db: Session, record_id: int) -> ProductionRecord:
        record = db.query(ProductionRecord).options(
            joinedload(ProductionRecord.machine),
            joinedload(ProductionRecord.frame),
            joinedload(ProductionRecord.shift),
            joinedload(ProductionRecord.operator),
            joinedload(ProductionRecord.supervisor),
            joinedload(ProductionRecord.customer)
        ).filter(ProductionRecord.id == record_id).first()
        
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Production record #{record_id} not found."
            )
        return record

    @classmethod
    def update_record(
        cls,
        db: Session,
        record_id: int,
        update_in: ProductionRecordUpdate,
        username: str = "supervisor",
        user_id: Optional[int] = None,
        role: Optional[str] = "Supervisor",
        ip_address: Optional[str] = None
    ) -> ProductionRecord:
        record = cls.get_record_by_id(db, record_id)

        # Enforce approval lock: Approved records require supervisor/admin override
        if record.approval_status == ApprovalStatusEnum.APPROVED.value and role not in ["Supervisor", "Administrator"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Approved records cannot be modified without Supervisor or Administrator authorization."
            )

        # Check duplicate if machine, date, shift, or serial changed
        new_machine = update_in.machine_id or record.machine_id
        new_date = update_in.date or record.date
        new_shift = update_in.shift_id or record.shift_id
        new_serial = update_in.motor_serial_number if update_in.motor_serial_number is not None else record.motor_serial_number
        if (new_machine != record.machine_id or new_date != record.date or new_shift != record.shift_id or new_serial != record.motor_serial_number):
            cls.check_duplicate(db, new_machine, new_date, new_shift, motor_serial_number=new_serial, exclude_id=record.id)

        prev_values = {
            "static_time": record.static_time,
            "mounting_time": record.mounting_time,
            "rotational_time": record.rotational_time,
            "dismantling_time": record.dismantling_time,
            "total_testing_time": record.total_testing_time,
            "cycle_time_hours": record.cycle_time_hours,
            "test_result": record.test_result,
            "nc_raised": record.nc_raised,
            "rework_time": record.rework_time
        }

        # Apply updates
        update_data = update_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(record, field, value)

        # Recalculate timing if any stage time was updated
        total_time, cycle_hours = cls.calculate_cycle_times(
            record.static_time,
            record.mounting_time,
            record.rotational_time,
            record.dismantling_time
        )
        record.total_testing_time = total_time
        record.cycle_time_hours = cycle_hours
        record.updated_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(record)

        # Audit
        log_audit(
            db=db,
            action="UPDATE",
            module="PRODUCTION",
            record_id=str(record.id),
            username=username,
            user_id=user_id,
            role=role,
            previous_values=prev_values,
            new_values={
                "total_testing_time": record.total_testing_time,
                "cycle_time_hours": record.cycle_time_hours,
                "test_result": record.test_result,
                "nc_raised": record.nc_raised,
                "rework_time": record.rework_time
            },
            ip_address=ip_address
        )

        return record

    @classmethod
    def approve_or_reject(
        cls,
        db: Session,
        record_id: int,
        approval_in: ProductionApprovalRequest,
        username: str = "supervisor",
        role: str = "Supervisor",
        ip_address: Optional[str] = None
    ) -> ProductionRecord:
        record = cls.get_record_by_id(db, record_id)

        action = approval_in.action.upper()
        if action not in ["APPROVE", "REJECT"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid approval action. Must be 'APPROVE' or 'REJECT'."
            )

        prev_status = record.approval_status
        if action == "APPROVE":
            record.approval_status = ApprovalStatusEnum.APPROVED.value
            record.rejection_reason = None
        else:
            record.approval_status = ApprovalStatusEnum.REJECTED.value
            record.rejection_reason = approval_in.rejection_reason

        record.approved_by_id = approval_in.supervisor_id
        record.approved_at = datetime.now(timezone.utc)
        record.updated_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(record)

        # Audit Log
        log_audit(
            db=db,
            action=action,
            module="PRODUCTION",
            record_id=str(record.id),
            username=username,
            user_id=approval_in.supervisor_id,
            role=role,
            previous_values={"approval_status": prev_status},
            new_values={
                "approval_status": record.approval_status,
                "approved_by_id": record.approved_by_id,
                "rejection_reason": record.rejection_reason
            },
            ip_address=ip_address
        )

        return record
