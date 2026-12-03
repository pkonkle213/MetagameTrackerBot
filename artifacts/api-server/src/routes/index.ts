import { Router, type IRouter } from "express";
import healthRouter from "./health";
import metagameRouter from "./metagame";

const router: IRouter = Router();

router.use(healthRouter);
router.use(metagameRouter);

export default router;
